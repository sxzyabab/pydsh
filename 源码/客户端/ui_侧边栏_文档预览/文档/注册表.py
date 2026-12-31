'按文件后缀登记预览实现。正文组件走带键的文档槽'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .后缀 import 文档文件名,规范化后缀,匹配后缀长度
if 仅类型检查:
    from ....依赖.cordis import 上下文

@数据类(frozen=True)
class 预览候选:
    '按后缀挑实现时的定义、登记序、档和匹配长度'
    定义:object
    登记序:int
    优先档:int
    长度:int

__all__=['匹配文档预览','二进制文档路径','文档预览注册表','预览表变了']

预览表变了='document-previews/registry-changed'#文档预览注册表广播

def 匹配文档预览(定义列表:list,路径:str)->list:
    '外部实现优先，然后更长的后缀，然后登记顺序'
    名=文档文件名(路径)
    候选=[]
    序号=0
    for 定义 in 定义列表:
        长度=匹配后缀长度(名,定义['extensions'])
        if 长度<=0:
            序号=序号+1
            continue
        档=0 if 定义.get('priority')=='builtin' else 1
        候选.append(预览候选(定义=定义,登记序=序号,优先档=档,长度=长度))
        序号=序号+1
    def 次序(项:预览候选)->tuple:
        '外部档优先，其次更长后缀，其次更早登记'
        return (-项.优先档,-项.长度,项.登记序)
    候选.sort(key=次序)
    结果=[]
    for 项 in 候选:
        结果.append(项.定义)
    return 结果

def 二进制文档路径(定义列表:list,路径:str)->bool:
    '有没有实现把这个文件名的后缀声明成二进制'
    名=文档文件名(路径)
    for 定义 in 定义列表:
        二进制=定义['binaryExtensions'] if 'binaryExtensions' in 定义 and 定义['binaryExtensions'] is not None else []
        if 匹配后缀长度(名,二进制)>0:
            return True
    return False

class 文档预览注册表:
    '当前还活着的全部实现，含优先级较低的备选'
    def __init__(自身,上下文:上下文):
        '空登记。登记变化由这个上下文广播'
        自身.上下文=上下文
        自身.已登记={}
        自身.快照=[]

    def 取快照(自身)->list:
        '登记变化前保持同一份列表'
        return 自身.快照

    def 订(自身,监听:可调用)->object:
        '登记名单变了就通知。广播不带载荷，监听直接收'
        return 自身.上下文.监听(预览表变了,监听)

    def 登记(自身,标识:str,扩展:list,标题:可调用,加载方式:str,换行:bool,
             二进制扩展:list|None=None,优先:'str'='builtin')->可调用:
        '登记元数据。重复的实现名，或 binaryExtensions 不在 extensions 里，都抛错'
        if 标识 in 自身.已登记:
            raise ValueError('documentPreviews: duplicate implementation "'+标识+'"')
        已声明=set()
        for 后缀 in 扩展:
            已声明.add(规范化后缀(后缀))
        二进制=[] if 二进制扩展 is None else 二进制扩展
        for 后缀 in 二进制:
            if 规范化后缀(后缀) not in 已声明:
                raise ValueError('documentPreviews: "'+标识+'" declares binary suffix "'+后缀+'" outside its extensions')
        定义={'id':标识,'extensions':扩展,'priority':优先,'title':标题,
            'loading':加载方式,'wrap':换行}
        if 二进制扩展 is not None:
            定义['binaryExtensions']=二进制扩展
        自身.已登记[标识]=定义
        自身.发布()
        活动={'值':True}
        def 拆除():
            '再调一次没有事'
            if 活动['值'] is False:
                return
            活动['值']=False
            del 自身.已登记[标识]
            自身.发布()
        return 拆除

    def 候选(自身,路径:str)->list:
        '按自动选择的顺序列出全部匹配实现'
        return 匹配文档预览(自身.快照,路径)

    def 发布(自身):
        '换成新快照并广播'
        自身.快照=list(自身.已登记.values())
        自身.上下文.广播(预览表变了)

文档预览注册表.register=文档预览注册表.登记
文档预览注册表.candidates=文档预览注册表.候选
