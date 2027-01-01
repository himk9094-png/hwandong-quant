import json,urllib.request,time
def g(u):
    for k in range(3):
        try:return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=20))
        except Exception as e:x=e;time.sleep(1)
    print("실패",u,x)
G=g("https://m.stock.naver.com/api/stocks/industry?page=1&pageSize=100")["groups"];O={}
for z in G:
    p=1
    while 1:
        r=g(f"https://m.stock.naver.com/api/stocks/industry/{z['no']}?page={p}&pageSize=100");s=(r or {}).get("stocks",[])
        for x in s:O[x["itemCode"]]=z["name"]
        if p*100>=z["totalCount"] or not s:break
        p+=1
    time.sleep(.1)
json.dump(O,open("sector.json","w"),ensure_ascii=False);print(len(G),len(O),sum(z["totalCount"] for z in G))
