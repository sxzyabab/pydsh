from __future__ import annotations
import threading
from urllib.parse import urljoin,urlparse
import requests

__all__=['排序模型源']

def 探测(网址:str,结果:list,探测锁:object):
    '一次 HEAD'
    try:
        应答=requests.head(网址,allow_redirects=True,timeout=30)
        if not 应答.ok:
            raise RuntimeError('模型源探测返回 HTTP '+str(应答.status_code))
        with 探测锁:
            if 结果[0] is None:
                结果[0]=网址
    except Exception:
        return

def 排序模型源(资产网址:str,源列表:list)->list:
    '先成功的 HEAD 优先，其余保留作下载回退'
    路径=urlparse(资产网址).path
    网址表=[]
    见过的网址=set()
    for 源 in 源列表:
        候选网址=urljoin(源.rstrip('/')+'/',路径.lstrip('/'))
        if 候选网址 not in 见过的网址:
            见过的网址.add(候选网址)
            网址表.append(候选网址)
    if len(网址表)==1:
        return 网址表
    首选=[None]#探测结果；探测线程按参数共享这个列表，不能换成 nonlocal
    探测锁=threading.Lock()
    线程=[]
    for 网址 in 网址表:
        探测线程=threading.Thread(target=探测,args=(网址,首选,探测锁),daemon=True)
        线程.append(探测线程)
        探测线程.start()
    for 探测线程 in 线程:
        探测线程.join()
    if 首选[0] is None:
        return 网址表
    return [首选[0]]+[候选网址 for 候选网址 in 网址表 if 候选网址!=首选[0]]
