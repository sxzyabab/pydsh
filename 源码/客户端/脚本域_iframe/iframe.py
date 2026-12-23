'同源 iframe 实现的脚本环境。页面由 pywebbridge 画，帧内文档与窗口直接取自那个 iframe 元素'
from __future__ import annotations
from pywebbridge.元素 import iframe as iframe元素
from ..脚本域 import 脚本域错误

__all__=['保留绑定名','iframe脚本域','创建iframe工厂']

保留绑定名=frozenset(('window','document','parent','top','self','globalThis','location'))#这些名字在帧内全局上已经存在


class iframe脚本域:
    '一个与页面共享普通对象引用的隔离全局环境'
    def __init__(自身,帧:object,窗口:object,文档:object,页面文档:object,选项:dict):
        '记下帧与它自己的窗口文档。窗口是 iframe 自己的窗口，不是应用页的'
        自身.标识=选项['id']
        自身.帧=帧
        自身.帧内窗口=窗口
        自身.文档=文档
        自身.页面文档=页面文档
        自身.已关闭=False

    def 暴露(自身,绑定表:dict):
        '把命名值装到帧内全局。名字已存在或对象不可扩展时抛错'
        自身._断言存活('expose')
        try:
            for 名 in 绑定表:
                if 名 in 保留绑定名 or 自身.帧内窗口[名]!=None:
                    raise 脚本域错误('expose',自身.标识,f'绑定 {名!r} 是保留名或已存在')
            if 自身.帧内窗口.Object.isExtensible(自身.帧内窗口)!=True:
                raise 脚本域错误('expose',自身.标识,'脚本域的全局对象不可扩展')
            for 名,值 in 绑定表.items():
                自身.帧内窗口.Object.defineProperty(自身.帧内窗口,名,{
                    'value':值,'enumerable':True,'writable':False,'configurable':False,
                })
        except 脚本域错误:
            raise
        except BaseException as 原因:
            raise 脚本域错误(
                'expose',自身.标识,f'脚本域 {自身.标识!r} 里无法装入绑定',原因=原因,
            ) from 原因

    def 执行(自身,脚本:dict):
        '把一个经典脚本装进帧内文档。加载失败或域已关闭时抛出'
        自身._断言存活('execute',脚本['url'])
        try:
            网址=自身.页面文档.创建元素('a')
            网址.href=脚本['url']
            绝对网址=网址.href
        except BaseException as 原因:
            raise 脚本域错误(
                'execute',自身.标识,f'无法解析 {脚本["url"]!r}',网址=脚本['url'],原因=原因,
            ) from 原因
        元素=自身.文档.创建元素('script')
        元素['async']=True
        元素.src=绝对网址
        try:
            自身.文档.head.追加子节点(元素)
        except BaseException as 原因:
            raise 脚本域错误(
                'execute',自身.标识,
                f'脚本域 {自身.标识!r} 里无法执行 {绝对网址!r}',网址=绝对网址,原因=原因,
            ) from 原因

    def 释放(自身):
        '关掉这一帧。重复调用无副作用'
        if 自身.已关闭:
            return
        自身.已关闭=True
        自身.帧.remove()

    def _断言存活(自身,阶段:str,网址:object=None):
        '已关闭时按阶段抛错'
        if not 自身.已关闭:
            return
        raise 脚本域错误(阶段,自身.标识,f'脚本域 {自身.标识!r} 已经释放',网址=网址)


def 创建iframe工厂(选项:dict)->dict:
    '捕获页面文档，直到被要求时才建 iframe'
    页面文档=选项['document']

    def 创建(创建选项:dict)->iframe脚本域:
        '建一个隐藏同源 iframe，并返回它的脚本域'
        帧=None
        try:
            帧名=f"realm-iframe-{创建选项['id']}"
            帧=iframe元素({
                'hidden':True,'tabIndex':-1,'aria-hidden':'true',
                'name':帧名,'title':帧名,'data-realm':创建选项['id'],
            })
            页面文档.body.追加子节点(帧)
            窗口=帧.contentWindow
            文档=帧.contentDocument
            if 窗口 is None or 文档 is None:
                raise 脚本域错误('create',创建选项['id'],'初始 iframe 文档不可用')
            文档.title=帧名
            return iframe脚本域(帧,窗口,文档,页面文档,创建选项)
        except 脚本域错误:
            if 帧 is not None:
                帧.remove()
            raise
        except BaseException as 原因:
            if 帧 is not None:
                帧.remove()
            raise 脚本域错误(
                'create',创建选项['id'],f'无法创建 iframe {创建选项["id"]!r}',原因=原因,
            ) from 原因

    return {'create':创建}
