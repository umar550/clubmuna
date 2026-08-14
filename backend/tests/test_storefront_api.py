import os, requests, pytest
from pathlib import Path
BASE_URL=os.environ.get('REACT_APP_BACKEND_URL') or next(x.split('=',1)[1] for x in Path('/app/frontend/.env').read_text().splitlines() if x.startswith('REACT_APP_BACKEND_URL='))
BASE_URL=BASE_URL.rstrip('/')

def test_products():
 r=requests.get(BASE_URL+'/api/products',timeout=10); assert r.status_code==200
 data=r.json(); assert len(data)>=6 and all('id' in p and 'price' in p for p in data)

def test_newsletter():
 r=requests.post(BASE_URL+'/api/newsletter',json={'email':'qa-api@example.com'},timeout=10); assert r.status_code==200; assert r.json()['success'] is True

def test_order():
 payload={'items':[{'id':'p1','qty':1}],'email':'qa-api@example.com','total':68}
 r=requests.post(BASE_URL+'/api/orders',json=payload,timeout=10); assert r.status_code==200
 data=r.json(); assert data['email']==payload['email'] and data['total']==68 and data['id'].startswith('MC-')

def test_newsletter_validation():
 r=requests.post(BASE_URL+'/api/newsletter',json={'email':'not-an-email'},timeout=10); assert r.status_code==200
