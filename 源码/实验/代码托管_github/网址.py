'GitHub 远端与拉取请求网址的解析，以及写进请求前的校验'
from __future__ import annotations
import json,re
from ...基础设施.通用工具 import 是否整值数

__all__=['是段名','核对仓库','解析远端网址','解析拉取请求网址']

段名正则=re.compile(r'^[A-Za-z0-9_.-]+$')

def 是段名(段文本:object)->bool:
    'GitHub 允许的主人或仓库名，且不是点路径'
    return isinstance(段文本,str) and 段名正则.fullmatch(段文本) is not None and 段文本!='.' and 段文本!='..'

def 核对仓库(引用:dict)->dict:
    '主人、仓库名和正整数编号都能写进请求时返回仓库，否则抛出'
    仓库=引用['repository']
    主人=仓库['owner']
    名称=仓库['name']
    if not 是段名(主人) or not 是段名(名称):
        raise RuntimeError('forge-github: invalid repository '+json.dumps(主人+'/'+名称,ensure_ascii=False))
    编号=引用['number']
    if not 是否整值数(编号) or 编号<=0:
        raise RuntimeError('forge-github：拉取请求编号无效 '+str(编号))
    return 仓库

def 解析远端网址(网址:str)->dict|None:
    """解析 Git 远端。
    接受 http(s)、ssh、git 和 scp 形式，可带 .git 或末尾斜杠。
    HTTP(S) 的端口算进宿主，SSH 和 Git 的端口不算。其他形式返回 None"""
    文本=网址.strip()
    方案=re.fullmatch(r'https?://(?:[^@/]+@)?([^/:]+(?::[0-9]+)?)/(.+)',文本,re.I)
    if 方案 is None:
        方案=re.fullmatch(r'(?:ssh|git)://(?:[^@/]+@)?([^/:]+)(?::[0-9]+)?/(.+)',文本,re.I)
    复制=None if 方案 is not None else re.fullmatch(r'(?:[^@/:]+@)?([^/:]+):(?!//)(.+)',文本)
    匹配=方案 if 方案 is not None else 复制
    if 匹配 is None:
        return None
    路径=re.sub(r'\.git$','',re.sub(r'/+$','',匹配.group(2)),flags=re.I)
    部分=路径.split('/')
    if len(部分)!=2:
        return None
    主人,名称=部分
    if not 是段名(主人) or not 是段名(名称):
        return None
    return {'host':匹配.group(1).lower(),'owner':主人,'name':名称}

def 解析拉取请求网址(网址:str)->dict|None:
    '解析拉取请求网页。允许编号后的路径、查询和片段。其他网址返回 None'
    匹配=re.fullmatch(r'https?://([^/]+)/([^/]+)/([^/]+)/pull/([0-9]+)(?:[/?#].*)?',网址.strip(),re.I)
    if 匹配 is None:
        return None
    宿主,主人,名称,数字文本=匹配.group(1),匹配.group(2),匹配.group(3),匹配.group(4)
    编号=int(数字文本)
    if not 是段名(主人) or not 是段名(名称) or 编号<=0:
        return None
    return {'host':宿主.lower(),'owner':主人,'name':名称,'number':编号}
