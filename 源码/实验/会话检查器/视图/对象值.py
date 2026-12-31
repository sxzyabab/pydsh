'只看一层的运行时对象。不转 JSON，也不去调用取值器'
from __future__ import annotations
lazy import datetime
lazy import json
lazy import re

class 集合属性:
    '数组或类型化数组上、下标以外的自有属性'
    def __init__(自身,原值:object,长度:int):
        '记下原集合和当时的长度，展开时再枚举'
        自身.原值=原值
        自身.长度=长度

class 检查器对象值:
    '一层的类型或标量预览。子项的取值器留到它自己展开时'
    def __init__(自身,原值:object):
        '记下原值，并生成不访问子项的标签'
        自身.原值=原值
        #容器才能展开；日期、正则和函数不能
        自身.可展开=原值 is not None and not isinstance(原值,(str,int,float,bool,datetime.datetime,datetime.date,re.Pattern))
        #日期用 ISO；无法表示时标 Invalid
        if isinstance(原值,datetime.datetime):
            try:
                文本=原值.isoformat()
            except ValueError:
                文本='Invalid'
            自身.标签='Date('+文本+')'
            自身.可展开=False
        elif isinstance(原值,re.Pattern):
            自身.标签=str(原值)
            自身.可展开=False
        #集合、数组、字节按类型化数组的样子标大小
        elif isinstance(原值,set):
            自身.标签='Set('+str(len(原值))+')'
        elif isinstance(原值,(list,tuple)):
            自身.标签='Array('+str(len(原值))+')'
        elif isinstance(原值,(bytes,bytearray)):
            自身.标签='Uint8Array('+str(len(原值))+')'
        elif isinstance(原值,集合属性):
            自身.标签='Object'
        elif isinstance(原值,dict):
            自身.标签='Object'
        elif 原值 is not None and not isinstance(原值,(str,int,float,bool)):
            自身.标签=type(原值).__name__ or 'Object'
        elif isinstance(原值,str):
            自身.标签=json.dumps(原值,ensure_ascii=False)
        elif callable(原值):
            自身.标签='[Function '+getattr(原值,'__name__','')+']'
            自身.可展开=False
        else:
            自身.标签=str(原值)
            自身.可展开=False

    def 条目(自身):
        '只枚举一层。不执行取值器，也不进入子值'
        原值=自身.原值
        #集合按序号交出成员，不再列别的字段
        if isinstance(原值,set):
            下标=0
            for 集合成员 in 原值:
                yield {'key':str(下标),'name':str(下标),'value':集合成员}
                下标=下标+1
            return
        #字节整段交出，不再拆下标
        if isinstance(原值,(bytes,bytearray)):
            yield {'key':'bytes','name':'bytes','value':原值}
            return
        #数组先给下标以外的属性，再给每个下标
        if isinstance(原值,(list,tuple)):
            yield {'key':'properties','name':'','properties':True,'value':集合属性(原值,len(原值))}
            下标=0
            while 下标<len(原值):
                字段名=str(下标)
                if isinstance(原值,dict):
                    yield {'key':str(字段名),'name':str(字段名),'value':原值.get(字段名)}
                elif isinstance(原值,(list,tuple)):
                    文本=str(字段名)
                    if 文本.isdigit() and int(文本)<len(原值):
                        yield {'key':文本,'name':文本,'value':原值[int(文本)]}
                    else:
                        yield {'key':文本,'name':文本,'value':None,'absent':True}
                else:
                    属性名=str(字段名)
                    字典=getattr(原值,'__dict__',None)
                    if isinstance(字典,dict) and 属性名 in 字典:
                        yield {'key':属性名,'name':属性名,'value':字典[属性名]}
                    else:
                        yield {'key':属性名,'name':属性名,'value':None,'accessor':True}
                下标=下标+1
            return
        if isinstance(原值,集合属性):
            目标=原值.原值
            #数组没有下标以外的自有字段
            if isinstance(目标,(list,tuple)):
                return
            字典=getattr(目标,'__dict__',None)
            if isinstance(字典,dict):
                下标=0
                for 字段名,内容 in 字典.items():
                    yield {'key':str(字段名),'name':str(字段名),'value':内容}
                    下标=下标+1
            return
        if isinstance(原值,dict):
            for 字段名,内容 in 原值.items():
                yield {'key':str(字段名),'name':str(字段名),'value':内容}
            return
        #类实例只走实例字典，不执行类上的取值器
        if 原值 is not None and not isinstance(原值,(str,int,float,bool)):
            字典=getattr(原值,'__dict__',None)
            if isinstance(字典,dict):
                for 字段名,内容 in 字典.items():
                    yield {'key':str(字段名),'name':str(字段名),'value':内容}
