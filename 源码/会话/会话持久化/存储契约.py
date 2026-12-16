'后端共享的存储校验：版本门、追加批物化与连续性（对齐 storage-contract.ts）'
from ...内核.会话 import 会话格式版本,已知会话事件类型,收养会话事件
from ...工具.值 import 快照json值,是否安全整数
from .异常 import 持久化错误,会话格式不支持错误,会话持久化损坏错误

def 断言已存标识(标识,元):
    '拒绝未绑定到请求会话 id 的已存元数据'
    if 元['id']!=标识:
        raise 持久化错误(f'已存会话身份不符：请求 {标识!r}，头里是 {元["id"]!r}')

def 断言版本(元,位置=None):
    '拒绝本构建无法读取的格式版本头'
    if 元['version']==会话格式版本:
        return
    拒绝(f'会话 {元["id"]!r} 的存盘格式是 v{元["version"]}，本构建只支持 v{会话格式版本}',位置)

def 拒绝(原因,位置):
    '带位置时把原始日志路径附在文案后面，一起抛出'
    if 位置 is None:
        raise 会话格式不支持错误(原因)
    raise 会话格式不支持错误(f'{原因} (原始日志: {位置.get("path")})',位置)

def 校验词汇(元,事件列表,位置=None):
    '只做词汇门：拒绝本构建不认识的事件类型与已退役的旧版 reason。不收养、不改动任何事件'
    for 事件 in 事件列表:
        类型=事件['type']
        if 类型 not in 已知会话事件类型 and 事件.get('ignorable') is not True:
            拒绝(f'会话 {元["id"]!r} 含本 harness 不认识且未标 ignorable 的事件类型 {类型!r}'
                f'（seq {事件["seq"]}），拒绝解释这份日志 — 它多半由更新的 harness 写出',位置)
        if 类型!='request/header':
            continue
        数据=事件.get('data')
        if isinstance(数据,dict) and 数据.get('reason')=='fallback':
            拒绝(f'会话 {元["id"]!r} 的 request/header 事件（seq {事件["seq"]}）'
                '用了已退役的旧版 reason "fallback"，拒绝解释这份日志',位置)

def 校验已存事件(元,事件列表,位置=None):
    '就地校验独占已存事件：先过词汇门，再收养并冻结'
    校验词汇(元,事件列表,位置)
    try:
        for 下标,事件 in enumerate(事件列表):
            事件列表[下标]=收养会话事件(事件)
    except 会话格式不支持错误:
        raise#格式拒绝不包装，原样抛出
    except BaseException as 错误:
        raise 会话持久化损坏错误(f'已存会话 {元["id"]!r} 校验失败：{错误}',错误)
    return 事件列表

def 物化会话头(会话头):
    '单次遍历校验并深快照传给 create 的会话头。字段全集校验在 解码头'
    try:
        快照=快照json值(会话头)
    except ValueError:
        raise TypeError('会话元数据必须能无损 JSON 序列化') from None
    if (not 是否安全整数(快照['createdAt'])) or 快照['createdAt']<0:
        raise TypeError('会话元数据的 createdAt 必须是非负安全整数')
    return 快照

def 物化追加批(事件列表):
    '校验并深快照追加批，使校验值正是持久化值'
    try:
        批次=快照json值(事件列表)
    except ValueError:
        raise TypeError('会话事件批含不能无损 JSON 序列化的数据') from None
    return 批次

__all__=[
    '断言已存标识','断言版本','校验词汇','校验已存事件','物化会话头','物化追加批',
]
