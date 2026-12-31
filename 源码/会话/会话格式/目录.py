'编译构建静态的当前格式物理编解码器目录'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from .上下文 import 会话格式事件收集器
lazy from .异常 import 会话格式错误,会话格式不支持迁移错误
lazy from .json import 会话格式json工具

@数据类(frozen=True)
class 头读结果:
    '一次不读事件行的头分类结果基类；三种具体分类各是一个变体'
    目标版本:int

@数据类(frozen=True)
class 当前头(头读结果):
    '头属于本构建的当代格式，已解码头并通过恢复校验'
    存储版本:int
    会话头:dict#落盘会话头属于线协议值，按白名单保持字典

@数据类(frozen=True)
class 不受支持头(头读结果):
    '头可读，但本构建不接受它的格式版本或词汇'
    存储版本:int|None
    原因:str

@数据类(frozen=True)
class 畸形头(头读结果):
    '头本身读不出来，无法判断格式'
    存储版本:int|None
    原因:str

def 读头结果转字典(结果:头读结果)->dict:
    '按读头线格式生成字典；缺席字段不写键，与既有消费方的读取形状一致'
    if isinstance(结果,当前头):
        return {
            'status':'current',
            'storedVersion':结果.存储版本,
            'targetVersion':结果.目标版本,
            'header':结果.会话头,
        }
    if isinstance(结果,不受支持头):
        字典={'status':'unsupported','targetVersion':结果.目标版本,'reason':结果.原因}
        if 结果.存储版本 is not None:
            字典['storedVersion']=结果.存储版本
        return 字典
    if isinstance(结果,畸形头):
        字典={'status':'malformed','targetVersion':结果.目标版本,'reason':结果.原因}
        if 结果.存储版本 is not None:
            字典['storedVersion']=结果.存储版本
        return 字典
    raise 会话格式错误('读头结果类型不认识：'+type(结果).__name__)

class 已编译会话格式目录:
    '不可变物理编解码器分发与当前格式恢复'

    def __init__(自身,选项:dict):
        '记下当代版本、编解码器映射与当代编码器'
        自身.当前版本=会话格式json工具.会话格式版本(选项['currentVersion'],'当前会话格式版本')
        自身.恢复当前版本头=选项['restoreCurrentHeader']
        自身.恢复当前版本=选项['restoreCurrent']
        自身.当代编码器=选项['currentEncoder']
        编解码器映射={}
        for 编解码器 in 选项['codecs']:
            版本=会话格式json工具.会话格式版本(编解码器.版本,'会话格式编解码器版本')
            if 版本 in 编解码器映射:
                raise 会话格式错误(f'会话格式编解码器 v{版本} 重复了')
            if isinstance(编解码器,dict):#映射则冻结副本
                编解码器映射[版本]=dict(编解码器)
            else:
                编解码器映射[版本]=编解码器
        if 自身.当前版本 not in 编解码器映射:
            raise 会话格式错误(f'缺少会话格式编解码器 v{自身.当前版本}')
        for 版本 in 编解码器映射.keys():
            if 版本>自身.当前版本:
                raise 会话格式错误(f'会话格式编解码器 v{版本} 比当前 v{自身.当前版本} 更新')
        自身.编解码器表=编解码器映射

    @staticmethod
    def 恒等产物(产物:dict)->dict:
        '原样返回产物；验证策略为 transformed 时用它跳过当代校验'
        return 产物

    def 读取头(自身,头值:object)->dict:
        '不读事件行地分类并翻译一头；出口一次转成读头线格式字典'
        return 读头结果转字典(自身.分类头(头值))

    def 分类头(自身,头值:object)->头读结果:
        '把一头分类成当前、不受支持或畸形三种判别联合之一'
        #版本读失败则整头记为畸形
        try:
            存储版本=会话格式json工具.检查会话格式版本(头值)
        except (会话格式错误,KeyError,TypeError) as 错误:#头不是对象或缺 version 时在此定型
            return 畸形头(自身.当前版本,None,str(错误))

        #比当代新，或根本不是当代，都记为不支持
        if 存储版本>自身.当前版本:
            return 不受支持头(
                自身.当前版本,
                存储版本,
                f'已存 Session 使用更新的格式 v{存储版本}；本构建写入 v{自身.当前版本}',
            )
        if 存储版本!=自身.当前版本:
            return 不受支持头(
                自身.当前版本,
                存储版本,
                f'本构建只读取格式 v{自身.当前版本}；已存 Session 是 v{存储版本}',
            )

        #当代头先解码再恢复；不支持迁移与其它失败分开返回
        编解码器=自身.编解码器表[自身.当前版本]
        try:
            逻辑头=会话格式json工具.快照会话格式头(编解码器.解码头(头值),f'format v{存储版本} header')
            会话头=会话格式json工具.快照会话格式头(自身.恢复当前版本头(逻辑头),'当前会话头恢复')
            if 会话头['version']!=自身.当前版本:
                raise 会话格式错误(
                    f'当前会话头恢复器返回了 v{会话头["version"]}，期望 v{自身.当前版本}',
                )
            return 当前头(自身.当前版本,存储版本,会话头)
        except (会话格式错误,KeyError,TypeError,ValueError) as 错误:
            if isinstance(错误,会话格式不支持迁移错误):
                return 不受支持头(自身.当前版本,存储版本,str(错误))
            return 畸形头(自身.当前版本,存储版本,str(错误))

    def 产物编解码器(自身,头值:object)->tuple:
        '解析存储版本并返回当代编解码器'
        存储版本=会话格式json工具.检查会话格式版本(头值)
        if 存储版本>自身.当前版本:
            raise 会话格式不支持迁移错误(
                f'已存 Session 使用更新的格式 v{存储版本}；本构建写入 v{自身.当前版本}',
            )
        if 存储版本!=自身.当前版本:
            raise 会话格式不支持迁移错误(
                f'本构建只读取格式 v{自身.当前版本}；已存 Session 是 v{存储版本}',
            )
        return 存储版本,自身.编解码器表[自身.当前版本]

    def 创建恢复(自身,头值:object,恢复选项:dict)->当代会话格式恢复:
        '创建一次单遍物理行恢复为当代逻辑事件'
        存储版本,编解码器=自身.产物编解码器(头值)
        解码器=编解码器.建解码器(头值,恢复选项['recovery'])
        源切口=解码器.头继承事件数
        恢复器=自身.恢复当前版本 if 恢复选项['validation']=='current' else 已编译会话格式目录.恒等产物
        return 当代会话格式恢复(解码器,源切口,恢复器,自身.当前版本)

    def 编码当代头(自身,会话头:dict,继承事件数:int)->dict:
        '编码一条当代物理头记录'
        if 会话格式json工具.检查会话格式版本(会话头)!=自身.当前版本:
            raise 会话格式错误(f'encodeCurrent 需要会话格式 v{自身.当前版本}')
        编码结果=自身.当代编码器.编码头(会话头,继承事件数)
        if 会话格式json工具.检查会话格式版本(编码结果)!=自身.当前版本:
            raise 会话格式错误('当前会话编解码器返回了非当前版本的头')
        return 编码结果

    def 编码当代事件(自身,事件:dict)->dict:
        '编码一条当代物理事件记录'
        return 自身.当代编码器.编码事件(事件)

class 当代会话格式恢复:
    '已是当代输入的物理行恢复'

    def __init__(自身,解码器:object,源继承事件数:int|None,恢复产物:可调用,当代版本:int):
        '记下解码器与恢复器'
        自身.解码器=解码器
        自身.源继承事件数=源继承事件数
        自身.恢复产物=恢复产物
        自身.当代版本=当代版本
        自身.头=解码器.头
        自身.收集器=会话格式事件收集器()

    def 解码行(自身,行值:object):
        '委托解码'
        自身.解码器.解码行(行值,自身.收集器)

    def 完成(自身)->dict:
        '完成解码并恢复当代产物'
        继承事件数=自身.解码器.完成(自身.收集器)
        if 自身.源继承事件数 is not None and 继承事件数!=自身.源继承事件数:
            raise 会话格式错误('流式解码器改变了预先声明的继承切口')
        产物={
            'header':自身.头,
            'inheritedEventCount':继承事件数,
            'events':tuple(自身.收集器.事件列表),
        }
        恢复结果=自身.恢复产物(产物)
        版本=恢复结果['header']['version']
        if 版本!=自身.当代版本:
            raise 会话格式错误(f'当前 Session 恢复器返回了 v{版本}，期望 v{自身.当代版本}')
        return 恢复结果

def 创建会话格式目录(选项:dict)->已编译会话格式目录:
    '编译构建静态的当前格式物理编解码器目录'
    return 已编译会话格式目录(选项)
