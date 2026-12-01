import json
import boto3
import struct
import math
import os
import logging
import traceback

logger = logging.getLogger()
logger.setLevel(logging.INFO)

REGION    = 'us-east-1'
BUCKET    = os.environ.get('VECTOR_BUCKET', 'fixyachips-vectors-980049663300')
INDEX_KEY = 'vectors/index.bin'
META_KEY  = 'vectors/metadata.json'
EMBED_ID  = os.environ.get('EMBED_MODEL',  'amazon.titan-embed-text-v2:0')
CLAUDE_ID = os.environ.get('CLAUDE_MODEL', 'us.anthropic.claude-haiku-4-5-20251001-v1:0')
DIMS      = 1024
TOP_K     = 3

s3      = boto3.client('s3', region_name=REGION)
bedrock = boto3.client('bedrock-runtime', region_name=REGION)

_vecs = None
_meta = None

def get_embedding(text):
    logger.info(f"Embedding with model: {EMBED_ID}")
    body = json.dumps({
        "inputText": text,
        "dimensions": DIMS,
        "normalize": True
    })
    r = bedrock.invoke_model(
        modelId=EMBED_ID,
        body=body,
        contentType='application/json',
        accept='application/json'
    )
    result = json.loads(r['body'].read())
    emb = result['embedding']
    logger.info(f"Embedding done — length {len(emb)}")
    return emb

def load_index():
    global _vecs, _meta
    if _vecs is not None:
        logger.info("Using cached index")
        return _vecs, _meta
    logger.info(f"Loading index from s3://{BUCKET}/{INDEX_KEY}")
    raw  = s3.get_object(Bucket=BUCKET, Key=INDEX_KEY)['Body'].read()
    n, d = struct.unpack('II', raw[:8])
    logger.info(f"Index header: {n} vectors, {d} dims")
    vecs = []
    off  = 8
    for _ in range(n):
        v = list(struct.unpack(f'{d}f', raw[off:off + d * 4]))
        vecs.append(v)
        off += d * 4
    meta_raw = s3.get_object(Bucket=BUCKET, Key=META_KEY)['Body'].read()
    _meta = json.loads(meta_raw)
    _vecs = vecs
    logger.info(f"Index loaded: {n} vectors, {len(_meta)} metadata entries")
    return _vecs, _meta

def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na  = math.sqrt(sum(x * x for x in a))
    nb  = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)

def search(qv, vecs, meta):
    scores = sorted(
        [(cosine(qv, v), i) for i, v in enumerate(vecs)],
        reverse=True
    )
    results = []
    for score, idx in scores[:TOP_K]:
        results.append({
            'score':    score,
            'question': meta[idx]['question'],
            'answer':   meta[idx]['answer'],
            'category': meta[idx]['category']
        })
    logger.info(f"Top match score: {results[0]['score']:.4f} — {results[0]['question'][:50]}")
    return results

def ask_claude(question, results):
    logger.info(f"Calling Claude: {CLAUDE_ID}")
    ctx = "\n\n".join(
        f"Q: {r['question']}\nA: {r['answer']}"
        for r in results
    )
    prompt = (
        "You are the Fixyachips Method assistant representing "
        "40+ years of master windshield repair knowledge from the "
        "original 1982 training lineage founded by Joshua Cane.\n\n"
        "Answer the question using the knowledge below. "
        "Be helpful, friendly, and concise. "
        "If relevant mention mobile service and training enrollment.\n\n"
        f"KNOWLEDGE:\n{ctx}\n\n"
        f"QUESTION: {question}\n\nANSWER:"
    )
    body = json.dumps({
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 400,
        "messages": [{"role": "user", "content": prompt}]
    })
    r = bedrock.invoke_model(
        modelId=CLAUDE_ID,
        body=body,
        contentType='application/json',
        accept='application/json'
    )
    result = json.loads(r['body'].read())
    answer = result['content'][0]['text']
    logger.info(f"Claude response length: {len(answer)}")
    return answer

def handler(event, context):
    logger.info(f"Event received: {json.dumps(event)}")
    logger.info(f"CLAUDE_MODEL env: {CLAUDE_ID}")
    logger.info(f"VECTOR_BUCKET env: {BUCKET}")

    try:
        # Parse message from event
        msg = ''

        # Try Connect event format
        params = event.get('Details', {}).get('Parameters', {})
        if params.get('userMessage'):
            msg = params['userMessage']
        elif params.get('InputText'):
            msg = params['InputText']

        # Try direct Lambda invoke format
        if not msg and event.get('userMessage'):
            msg = event['userMessage']

        # Try API Gateway format
        if not msg and event.get('body'):
            try:
                body_json = json.loads(event['body'])
                msg = body_json.get('userMessage', '')
            except Exception:
                pass

        logger.info(f"Parsed message: '{msg}'")

        if not msg:
            return _resp(200,
                "Ask me anything about windshield repair "
                "or the Fixyachips Method training program.",
                '0', 'general')

        # Step 1 — Embed
        qv = get_embedding(msg)

        # Step 2 — Search
        vecs, meta = load_index()
        results    = search(qv, vecs, meta)

        # Step 3 — Generate answer
        answer = ask_claude(msg, results)

        top = results[0] if results else {}
        return _resp(
            200,
            answer,
            str(round(top.get('score', 0), 3)),
            top.get('category', 'general'),
            top.get('question', '')
        )

    except Exception as e:
        logger.error(f"HANDLER ERROR: {str(e)}")
        logger.error(traceback.format_exc())
        return _resp(500,
            "I am having trouble right now. "
            "Please call us directly or try again shortly.",
            '0', 'error')

def _resp(code, answer, confidence, category, matched=''):
    body = json.dumps({
        'statusCode':      code,
        'answer':          answer,
        'confidence':      confidence,
        'category':        category,
        'matchedQuestion': matched
    })
    return {
        'statusCode': code,
        'headers': {
            'Content-Type':                'application/json',
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Methods':'POST,OPTIONS',
            'Access-Control-Allow-Headers':'Content-Type'
        },
        'body': body
    }
