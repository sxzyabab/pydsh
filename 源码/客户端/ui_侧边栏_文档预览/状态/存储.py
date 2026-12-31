'预览自己的状态：读过的页，以及读者怎么看这些页'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类,field as 字段
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['文档签状态','文本状态','文本存储','文本存储变了']

文本存储变了='document-previews/text-changed'#文本存储每次写入后广播


@数据类
class 文档签状态:
    '一个标签在读取、滚动、切换或应答任何事前的状态'
    自动刷新:bool=True
    资源已变:bool=False
    加载修订:int=0
    版本:object=None
    观察版本:object=None
    已读页:dict=字段(default_factory=dict)
    到尾:bool=False
    加载中:bool=False
    失败:object=None
    滚动顶:int=0
    换行:bool=True
    导航修订:object=None
    查看器标识:object=None
    内容渲染器标识:object=None
    模式:object=None
    完整:object=None


@数据类
class 文本状态:
    '按标签分桶的查看状态'
    按签:dict=字段(default_factory=dict)


class 文本存储:
    '按标签分桶的查看状态。写入用方法，变化用 context 广播'
    def __init__(自身,上下文:上下文):
        '状态就长在存储上'
        自身.上下文=上下文
        自身.状态=文本状态()

    def 读快照(自身)->文本状态:
        '当前状态。两次变化之间是同一个对象'
        return 自身.状态

    def 订(自身,监听:可调用)->object:
        '预览状态变了就通知。广播不带载荷，监听直接收'
        return 自身.上下文.监听(文本存储变了,监听)

    def 分桶(自身,标签标识:object)->文档签状态:
        '一个标签的桶，首次写入时创建'
        if 标签标识 not in 自身.状态.按签:
            自身.状态.按签[标签标识]=文档签状态()
        return 自身.状态.按签[标签标识]

    def 切换自动刷新(自身,标签标识:object):
        '打开或关掉自动刷新'
        桶=自身.分桶(标签标识)
        桶.自动刷新=not 桶.自动刷新
        自身.上下文.广播(文本存储变了)

    def 资源已变(自身,标签标识:object):
        '依赖的文件元数据变了'
        自身.分桶(标签标识).资源已变=True
        自身.上下文.广播(文本存储变了)

    def 已选(自身,标签标识:object,渲染器标识:object):
        '记下或清除显式查看器选择'
        自身.分桶(标签标识).查看器标识=渲染器标识
        自身.上下文.广播(文本存储变了)

    def 加载中(自身,标签标识:object,模式:object=None,观察版本:object=None,内容渲染器标识:object=None):
        '标记一次读取在飞行中。后到的页保留最初观察到的版本'
        桶=自身.分桶(标签标识)
        if 桶.版本 is None and 桶.加载中 is False:
            桶.观察版本=观察版本
        桶.内容渲染器标识=内容渲染器标识
        桶.加载中=True
        桶.失败=None
        if 模式 is not None:
            桶.模式=模式
        自身.上下文.广播(文本存储变了)

    def 已渲染(自身,标签标识:object,修订:object,版本:object):
        '渲染器自有加载完成。修订对不上就什么都不写'
        桶=自身.状态.按签.get(标签标识)
        if 桶 is None or 桶.模式!='renderer' or 桶.加载修订!=修订:
            return
        桶.版本=版本
        桶.加载中=False
        自身.上下文.广播(文本存储变了)

    def 渲染器失败(自身,标签标识:object,修订:object):
        '结束一次失败的渲染器加载'
        桶=自身.状态.按签.get(标签标识)
        if 桶 is None or 桶.模式!='renderer' or 桶.加载修订!=修订:
            return
        桶.加载中=False
        自身.上下文.广播(文本存储变了)

    def 完成(自身,标签标识:object,文件:dict):
        '记下本视图的完整字节结果'
        桶=自身.分桶(标签标识)
        桶.完整=文件
        桶.版本=文件['version']
        桶.到尾=True
        桶.加载中=False
        桶.失败=None
        自身.上下文.广播(文本存储变了)

    def 页(自身,标签标识:object,页结果:dict):
        '保留一页。较新文件版本会使旧版页失效'
        桶=自身.分桶(标签标识)
        if 桶.版本 is not None and 桶.版本!=页结果['version']:
            桶.已读页={}
        桶.版本=页结果['version']
        桶.已读页[页结果['offset']]={'text':页结果['text'],'lines':页结果['lines']}
        桶.到尾=页结果['eof']
        桶.加载中=False
        桶.失败=None
        自身.上下文.广播(文本存储变了)

    def 已失败(自身,标签标识:object,失败:object):
        '记下页读取失败原因。已持有的页保留'
        桶=自身.分桶(标签标识)
        桶.加载中=False
        桶.失败=失败
        自身.上下文.广播(文本存储变了)

    def 重置(自身,标签标识:object):
        '丢掉每一页、保留视图，以便从第一行重读'
        桶=自身.分桶(标签标识)
        桶.资源已变=False
        桶.加载修订=桶.加载修订+1
        桶.已读页={}
        桶.完整=None
        桶.到尾=False
        桶.版本=None
        桶.观察版本=None
        桶.加载中=False
        桶.失败=None
        自身.上下文.广播(文本存储变了)

    def 已滚动(自身,标签标识:object,滚动顶:int):
        '记下一个标签正文滚到何处'
        自身.分桶(标签标识).滚动顶=滚动顶
        自身.上下文.广播(文本存储变了)

    def 已切换换行(自身,标签标识:object):
        '在换行与不换行之间切换一个标签'
        桶=自身.分桶(标签标识)
        桶.换行=not 桶.换行
        自身.上下文.广播(文本存储变了)

    def 已导航(自身,标签标识:object,修订:object):
        '记下正文已应答一次导航'
        自身.分桶(标签标识).导航修订=修订
        自身.上下文.广播(文本存储变了)

    def 遗忘(自身,标签标识:object):
        '丢掉一个标签的状态'
        自身.状态.按签.pop(标签标识,None)
        自身.上下文.广播(文本存储变了)
