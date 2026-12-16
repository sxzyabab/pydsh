'编译构建静态的当前格式物理编解码器目录'
from .上下文 import 会话格式事件收集器
from .异常 import 会话格式错误,会话格式不支持迁移错误
from .json import (
    检查会话格式版本,
    快照会话格式头,
    会话格式版本,
)

def 畸形结果(目标版本,错误,存储版本=None):
    '构造畸形头读结果'
    结果={'status':'malformed','targetVersion':目标版本,'reason':str(错误)}
    if 存储版本 is not None:
        结果['storedVersion']=存储版本
    return 结果

def 恒等产物(产物):
    '原样返回产物'
    return 产物

def 完成解码器(解码器,上下文,源继承事件数):
    '完成行校验并校验预声明切口'
    继承事件数=解码器.完成(上下文)
    if 源继承事件数 is not None and 继承事件数!=源继承事件数:
        raise 会话格式错误('流式解码器改变了预先声明的继承切口')
    return 继承事件数

def 恢复当代版本(产物,当代版本):
    '断言恢复器返回当代版本产物'
    if 产物['header']['version']!=当代版本:
        raise 会话格式错误(
            f"当前 Session 恢复器返回了 v{产物['header']['version']}，期望 v{当代版本}",
        )
    return 产物

def 创建会话格式目录(选项):
    '编译构建静态的当前格式物理编解码器目录'
    return 已编译会话格式目录(选项)

class 已编译会话格式目录:
    '不可变物理编解码器分发与当前格式恢复'
    def __init__(自身,选项):
        '记下当代版本、编解码器映射与当代编码器'
        自身.当前版本=会话格式版本(选项['currentVersion'],'当前会话格式版本')
        自身.恢复当前版本头=选项['restoreCurrentHeader']
        自身.恢复当前版本=选项['restoreCurrent']
        自身.当代编码器=选项['currentEncoder']
        编解码器映射={}
        for 编解码器 in 选项['codecs']:
            版本=会话格式版本(编解码器.版本,'会话格式编解码器版本')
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

    def 读取头(自身,头值):
        '不读事件行地分类并翻译一头'
        #版本读失败则整头记为畸形
        存储版本=None
        try:
            存储版本=检查会话格式版本(头值)
        except BaseException as 错误:
            return 畸形结果(自身.当前版本,错误)

        #比当代新，或根本不是当代，都记为不支持
        if 存储版本>自身.当前版本:
            return {
                'status':'unsupported',
                'storedVersion':存储版本,
                'targetVersion':自身.当前版本,
                'reason':f'已存 Session 使用更新的格式 v{存储版本}；本构建写入 v{自身.当前版本}',
            }
        if 存储版本!=自身.当前版本:
            return {
                'status':'unsupported',
                'storedVersion':存储版本,
                'targetVersion':自身.当前版本,
                'reason':f'本构建只读取格式 v{自身.当前版本}；已存 Session 是 v{存储版本}',
            }

        #当代头先解码再恢复；不支持迁移与其它失败分开返回
        编解码器=自身.编解码器表[自身.当前版本]
        try:
            逻辑头=快照会话格式头(编解码器.解码头(头值),'format v'+str(存储版本)+' header')
            会话头=快照会话格式头(自身.恢复当前版本头(逻辑头),'当前会话头恢复')
            if 会话头['version']!=自身.当前版本:
                raise 会话格式错误(
                    '当前会话头恢复器返回了 v'+str(会话头['version'])
                    +'，期望 v'+str(自身.当前版本),
                )
            return {
                'status':'current',
                'storedVersion':存储版本,
                'targetVersion':自身.当前版本,
                'header':会话头,
            }
        except BaseException as 错误:
            if isinstance(错误,会话格式不支持迁移错误):
                return {
                    'status':'unsupported',
                    'storedVersion':存储版本,
                    'targetVersion':自身.当前版本,
                    'reason':str(错误),
                }
            return 畸形结果(自身.当前版本,错误,存储版本)

    def 产物编解码器(自身,头值):
        '解析存储版本并返回当代编解码器'
        存储版本=检查会话格式版本(头值)
        if 存储版本>自身.当前版本:
            raise 会话格式不支持迁移错误(
                f'已存 Session 使用更新的格式 v{存储版本}；本构建写入 v{自身.当前版本}',
            )
        if 存储版本!=自身.当前版本:
            raise 会话格式不支持迁移错误(
                f'本构建只读取格式 v{自身.当前版本}；已存 Session 是 v{存储版本}',
            )
        return 存储版本,自身.编解码器表[自身.当前版本]

    def 创建恢复(自身,头值,恢复选项):
        '创建一次单遍物理行恢复为当代逻辑事件'
        存储版本,编解码器=自身.产物编解码器(头值)
        解码器=编解码器.建解码器(头值,恢复选项['recovery'])
        源切口=getattr(解码器,'headerInheritedEventCount',None)
        恢复器=自身.恢复当前版本 if 恢复选项['validation']=='current' else 恒等产物
        return 当代会话格式恢复(解码器,源切口,恢复器,自身.当前版本)

    def 编码当代头(自身,会话头,继承事件数):
        '编码一条当代物理头记录'
        if 检查会话格式版本(会话头)!=自身.当前版本:
            raise 会话格式错误(f'encodeCurrent 需要会话格式 v{自身.当前版本}')
        编码结果=自身.当代编码器.编码头(会话头,继承事件数)
        if 检查会话格式版本(编码结果)!=自身.当前版本:
            raise 会话格式错误('当前会话编解码器返回了非当前版本的头')
        return 编码结果

    def 编码当代事件(自身,事件):
        '编码一条当代物理事件记录'
        return 自身.当代编码器.编码事件(事件)

class 当代会话格式恢复:
    '已是当代输入的物理行恢复'
    def __init__(自身,解码器,源继承事件数,恢复产物,当代版本):
        '记下解码器与恢复器'
        自身.解码器=解码器
        自身.源继承事件数=源继承事件数
        自身.恢复产物=恢复产物
        自身.当代版本=当代版本
        自身.头=解码器.头
        自身.收集器=会话格式事件收集器()

    def 解码行(自身,行值):
        '委托解码'
        自身.解码器.解码行(行值,自身.收集器)

    def 完成(自身):
        '完成解码并恢复当代产物'
        继承事件数=完成解码器(
            自身.解码器,
            自身.收集器,
            自身.源继承事件数,
        )
        return 恢复当代版本(自身.恢复产物({
            'header':自身.头,
            'inheritedEventCount':继承事件数,
            'events':tuple(自身.收集器.values),
        }),自身.当代版本)
