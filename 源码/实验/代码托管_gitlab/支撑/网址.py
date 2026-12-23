'GitLab 远端与合并请求网址的解析，以及写进请求前的校验'
from __future__ import annotations
import json,re
from urllib.parse import quote,unquote
from ....基础设施.通用工具 import 是否整值数

__all__=[
    '是段名','核对项目','合并请求路径','解析远端网址','解析合并请求网址',
    '解析议题网址','编码路径','做成仓库','头像网址',
]

段名正则=re.compile(r'^[A-Za-z0-9_.-]+$')

def 是段名(段文本:object)->bool:
    'GitLab 允许的组或项目路径段，且不是点路径'
    return isinstance(段文本,str) and 段名正则.fullmatch(段文本) is not None and 段文本!='.' and 段文本!='..'

def 定位(宿主:str,部分:list)->dict|None:
    '拆出命名空间与项目；任一段非法则 None'
    if len(部分)<2 or not all(是段名(段) for 段 in 部分):
        return None
    return {'host':宿主.lower(),'owner':'/'.join(部分[:-1]),'name':部分[-1]}

def 核对项目(引用:dict)->str:
    '主人、项目名和正整数编号都能写进请求时返回完整路径'
    仓库=引用['repository']
    主人=仓库['owner']
    名称=仓库['name']
    if not all(是段名(段) for 段 in 主人.split('/')) or not 是段名(名称):
        raise RuntimeError('forge-gitlab: invalid project '+json.dumps(主人+'/'+名称,ensure_ascii=False))
    编号=引用['number']
    if not 是否整值数(编号) or 编号<=0:
        raise RuntimeError('forge-gitlab：合并请求编号无效 '+str(编号))
    return 主人+'/'+名称

def 合并请求路径(引用:dict)->str:
    'REST 路径前缀 projects/<编码路径>/merge_requests/<iid>'
    return 'projects/'+quote(核对项目(引用),safe='')+'/merge_requests/'+str(引用['number'])

def 解析远端网址(网址:str)->dict|None:
    """解析 Git 远端。
    接受 http(s)、ssh、git 和 scp 形式，可带 .git 或末尾斜杠，命名空间可嵌套。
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
    return 定位(匹配.group(1),路径.split('/'))

def 解析合并请求网址(网址:str)->dict|None:
    '解析合并请求网页。允许编号后的路径、查询和片段。其他网址返回 None'
    匹配=re.fullmatch(r'https?://([^/]+)/(.+?)/-/merge_requests/([0-9]+)(?:[/?#].*)?',网址.strip(),re.I)
    if 匹配 is None:
        return None
    宿主,路径,数字文本=匹配.group(1),匹配.group(2),匹配.group(3)
    编号=int(数字文本)
    解析=定位(宿主,路径.split('/'))
    if 解析 is None or 编号<=0:
        return None
    结果=dict(解析)
    结果['number']=编号
    return 结果

def 解析议题网址(网址:str)->dict|None:
    '解析议题或工作项网页。其他网址返回 None'
    匹配=re.fullmatch(r'https?://([^/]+)/(.+?)/-/(?:issues|work_items)/([0-9]+)(?:[/?#].*)?',网址.strip(),re.I)
    if 匹配 is None:
        return None
    解析=定位(匹配.group(1),匹配.group(2).split('/'))
    if 解析 is None:
        return None
    结果=dict(解析)
    结果['number']=int(匹配.group(3))
    return 结果

def 编码路径(路径:str)->str:
    '路径按段做百分号编码，供 API 路径和网页使用'
    return '/'.join(quote(段,safe='') for 段 in 路径.split('/'))

def 做成仓库(位置:dict)->dict:
    'gitlab 家族的仓库 dict'
    return {'forge':'gitlab','host':位置['host'],'owner':位置['owner'],'name':位置['name']}

def 头像网址(宿主:str,网址:object)->object:
    '相对路径补成 https；没有则原样'
    if isinstance(网址,str) and 网址.startswith('/'):
        return 'https://'+宿主+网址
    return 网址
