'GitLab 远端与合并请求网址的解析，以及写进请求前的校验'
from __future__ import annotations
lazy import json,re
lazy from urllib.parse import quote,unquote
lazy from ....基础设施.通用工具 import 是否整值数

__all__=['网址工具']

段名正则=re.compile(r'^[A-Za-z0-9_.-]+$')

class 网址工具:
    'GitLab 路径段、项目路径、合并请求 REST 前缀与仓库 dict'
    @staticmethod
    def 是段名(段文本:object)->bool:
        'GitLab 允许的组或项目路径段，且不是点路径'
        return isinstance(段文本,str) and 段名正则.fullmatch(段文本) is not None and 段文本!='.' and 段文本!='..'

    @staticmethod
    def 定位(宿主:str,部分:list)->dict|None:
        '拆出命名空间与项目；任一段非法则 None'
        if len(部分)<2 or not all(网址工具.是段名(段) for 段 in 部分):
            return None
        return {'host':宿主.lower(),'owner':'/'.join(部分[:-1]),'name':部分[-1]}

    @staticmethod
    def 核对项目(引用:dict)->str:
        '主人、项目名和正整数编号都能写进请求时返回完整路径'
        仓库=引用['repository']
        主人=仓库['owner']
        名称=仓库['name']
        if not all(网址工具.是段名(段) for 段 in 主人.split('/')) or not 网址工具.是段名(名称):
            raise RuntimeError('forge-gitlab: invalid project '+json.dumps(主人+'/'+名称,ensure_ascii=False))
        编号=引用['number']
        if not 是否整值数(编号) or 编号<=0:
            raise RuntimeError('forge-gitlab：合并请求编号无效 '+str(编号))
        return 主人+'/'+名称

    @staticmethod
    def 合并请求路径(引用:dict)->str:
        'REST 路径前缀 projects/<编码路径>/merge_requests/<iid>'
        return 'projects/'+quote(网址工具.核对项目(引用),safe='')+'/merge_requests/'+str(引用['number'])

    @staticmethod
    def 做成仓库(位置:dict)->dict:
        'gitlab 家族的仓库 dict'
        return {'forge':'gitlab','host':位置['host'],'owner':位置['owner'],'name':位置['name']}

    @staticmethod
    def 头像网址(宿主:str,网址:object)->object:
        '相对路径补成 https；没有则原样'
        if isinstance(网址,str) and 网址.startswith('/'):
            return 'https://'+宿主+网址
        return 网址
