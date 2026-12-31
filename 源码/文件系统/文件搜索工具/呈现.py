'把搜索卡片 meta 压进字节预算，并把存下来的 meta 收成卡片'
from __future__ import annotations
lazy from ...基础设施.通用工具 import utf8字节数
lazy from ...基础设施.通用工具 import 紧凑json编码

class 搜索卡片工具:
    '搜索卡片 meta 的预算裁剪与反解'

    @staticmethod
    def 限制元字节(元:dict,最大元字节:int)->dict:
        """丢掉尾部文件组或路径，直到序列化结果放进 maxMetaBytes。丢掉任何一项时 truncated 为真，total 保持不变。
        只剩一项仍然放不下时保留这一项。shape、files、paths、truncated 是卡片协议字段。
        """
        if utf8字节数(紧凑json编码(元))<=最大元字节:
            return 元
        if 元['shape']=='matches':
            if 'files' not in 元 or 元['files'] is None:
                文件列表=[]
            else:
                文件列表=list(元['files'])
            while len(文件列表)>1 and utf8字节数(紧凑json编码({**元,'files':文件列表,'truncated':True}))>最大元字节:
                文件列表.pop()
            return {**元,'files':文件列表,'truncated':True}
        if 'paths' not in 元 or 元['paths'] is None:
            路径列表=[]
        else:
            路径列表=list(元['paths'])
        while len(路径列表)>1 and utf8字节数(紧凑json编码({**元,'paths':路径列表,'truncated':True}))>最大元字节:
            路径列表.pop()
        return {**元,'paths':路径列表,'truncated':True}

    @staticmethod
    def 搜索视图自元(元:object)->dict|None:
        '把存下来的 meta 收成搜索卡片。对不上就返回 None。空的 files 或 paths 仍是一张卡片。'
        if not isinstance(元,dict):
            return None
        #truncated 与 total 先收成布尔和整数，浮点整值也算
        已截断=元['truncated'] if 'truncated' in 元 else None
        总数=元['total'] if 'total' in 元 else None
        if isinstance(总数,bool):
            return None
        if isinstance(总数,float) and 总数.is_integer():
            总数=int(总数)
        if not isinstance(已截断,bool) or not isinstance(总数,int):
            return None
        形态=元['shape'] if 'shape' in 元 else None
        if 形态=='matches':
            #逐个文件、逐条命中核对 path、lineNumber、line
            文件列表=元['files'] if 'files' in 元 else None
            if not isinstance(文件列表,list):
                return None
            for 文件 in 文件列表:
                if not isinstance(文件,dict):
                    return None
                路径=文件['path'] if 'path' in 文件 else None
                命中列表=文件['matches'] if 'matches' in 文件 else None
                if not isinstance(路径,str) or not isinstance(命中列表,list):
                    return None
                for 命中 in 命中列表:
                    if not isinstance(命中,dict):
                        return None
                    行号=命中['lineNumber'] if 'lineNumber' in 命中 else None
                    行=命中['line'] if 'line' in 命中 else None
                    if isinstance(行号,bool):
                        return None
                    if isinstance(行号,float) and 行号.is_integer():
                        行号=int(行号)
                    if not isinstance(行号,int) or not isinstance(行,str):
                        return None
            return {'card':'search','shape':'matches','files':文件列表,'truncated':已截断,'total':总数}
        if 形态=='paths':
            路径列表=元['paths'] if 'paths' in 元 else None
            if not isinstance(路径列表,list):
                return None
            for 路径 in 路径列表:
                if not isinstance(路径,str):
                    return None
            return {'card':'search','shape':'paths','paths':路径列表,'truncated':已截断,'total':总数}
        return None
