#!/usr/bin/env python3
import json, boto3, struct, io, sys

BUCKET    = 'fixyachips-vectors-980049663300'
INDEX_KEY = 'vectors/index.bin'
META_KEY  = 'vectors/metadata.json'
QA_FILE   = 'qa_master.json'
REGION    = 'us-east-1'
MODEL_ID  = 'amazon.titan-embed-text-v2:0'
DIMS      = 1024

s3      = boto3.client('s3', region_name=REGION)
bedrock = boto3.client('bedrock-runtime', region_name=REGION)

def embed(text):
    r = bedrock.invoke_model(
        modelId=MODEL_ID,
        body=json.dumps({"inputText":text,"dimensions":DIMS,"normalize":True}),
        contentType='application/json', accept='application/json')
    return json.loads(r['body'].read())['embedding']

def build_index(vecs):
    n, d = len(vecs), len(vecs[0])
    buf  = io.BytesIO()
    buf.write(struct.pack('II', n, d))
    for v in vecs:
        buf.write(struct.pack(f'{d}f', *v))
    return buf.getvalue()

def main():
    with open(QA_FILE) as f:
        pairs = json.load(f)
    print(f"Embedding {len(pairs)} Q&A pairs...")
    vecs, meta = [], []
    for i, p in enumerate(pairs):
        try:
            v = embed(f"Question: {p['question']}\nAnswer: {p['answer']}")
            vecs.append(v)
            meta.append({
                'id':p['id'],
                'question':p['question'],
                'answer':p['answer'],
                'category':p.get('category','general')
            })
            print(f"  [{i+1:02d}/{len(pairs)}] {p['id']} ✓")
        except Exception as e:
            print(f"  [{i+1:02d}/{len(pairs)}] {p['id']} ERROR: {e}")
    if not vecs:
        print("No embeddings generated. Check Bedrock access.")
        sys.exit(1)
    idx = build_index(vecs)
    s3.put_object(Bucket=BUCKET, Key=INDEX_KEY, Body=idx,
                  ContentType='application/octet-stream')
    s3.put_object(Bucket=BUCKET, Key=META_KEY,
                  Body=json.dumps(meta, indent=2),
                  ContentType='application/json')
    print(f"\n✅ Done — {len(vecs)}/{len(pairs)} pairs indexed")
    print(f"   s3://{BUCKET}/{INDEX_KEY}")
    print(f"   s3://{BUCKET}/{META_KEY}")

if __name__ == '__main__':
    main()
