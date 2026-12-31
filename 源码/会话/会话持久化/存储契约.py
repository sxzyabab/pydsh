'后端共享的存储校验：版本门、追加批物化与连续性（对齐 storage-contract.ts）'
from __future__ import annotations
lazy from ...内核.会话 import 会话格式版本,已知会话事件类型,会话事件工具,会话事件
lazy from ...基础设施.通用工具 import 是否整值数
lazy from ...工具.值 import json值工具
lazy from .异常 import 持久化错误,会话格式不支持错误,会话持久化损坏错误

__all__=[
    '存储契约工具',
]


class 存储契约工具:
    '一份已存载荷与一次追加批的校验机械。入参是落盘线协议字典，本类只读它们，不改后端契约形状'

    @staticmethod
    def 断言已存标识(标识:str,元:dict):
        '拒绝未绑定到请求会话 id 的已存元数据'
        if 元['id']!=标识:
            raise 持久化错误(f'已存会话身份不符：请求 {标识!r}，头里是 {元["id"]!r}')

    @staticmethod
    def 断言版本(元:dict,位置:dict|None=None):
        '拒绝本构建无法读取的格式版本头'
        if 元['version']==会话格式版本:
            return
        存储契约工具.拒绝(f'会话 {元["id"]!r} 的存盘格式是 v{元["version"]}，本构建只支持 v{会话格式版本}',位置)

    @staticmethod
    def 拒绝(原因:str,位置:dict|None):
        '带位置时把原始日志路径附在文案后面，一起抛出'
        if 位置 is None:
            raise 会话格式不支持错误(原因)
        raise 会话格式不支持错误(f'{原因} (原始日志: {位置.get("path")})',位置)

    @staticmethod
    def 校验词汇(元:dict,事件列表:list|tuple,位置:dict|None=None):
        '只做词汇门：拒绝本构建不认识的事件类型与已退役的旧版 reason。不收养、不改动任何事件'
        for 事件 in 事件列表:
            类型=事件.类型
            if 类型 not in 已知会话事件类型 and not 事件.可忽略:
                存储契约工具.拒绝(
                    f'会话 {元["id"]!r} 含本 harness 不认识且未标 ignorable 的事件类型 {类型!r}'
                    f'（seq {事件.序号}），拒绝解释这份日志 — 它多半由更新的 harness 写出',位置)
            if 类型!='request/header':
                continue
            数据=事件.数据
            if isinstance(数据,dict) and 数据.get('reason')=='fallback':
                存储契约工具.拒绝(
                    f'会话 {元["id"]!r} 的 request/header 事件（seq {事件.序号}）'
                    '用了已退役的旧版 reason "fallback"，拒绝解释这份日志',位置)

    @staticmethod
    def 校验已存事件(元:dict,事件列表:list,位置:dict|None=None)->list:
        '就地校验独占已存事件：先过词汇门，再收养并冻结'
        存储契约工具.校验词汇(元,事件列表,位置)
        try:
            for 下标,事件 in enumerate(事件列表):
                事件列表[下标]=会话事件工具.收养会话事件(事件)
        except 会话格式不支持错误:
            raise#格式拒绝不包装，原样抛出
        except BaseException as 错误:
            raise 会话持久化损坏错误(f'已存会话 {元["id"]!r} 校验失败：{错误}',错误)
        return 事件列表

    @staticmethod
    def 物化会话头(会话头:dict)->dict:
        '单次遍历校验并深快照传给 create 的会话头。字段全集校验在 解码头'
        try:
            快照=json值工具.快照json值(会话头)
        except ValueError:
            raise TypeError('会话元数据必须能无损 JSON 序列化') from None
        if (not 是否整值数(快照['createdAt'])) or 快照['createdAt']<0:
            raise TypeError('会话元数据的 createdAt 必须是非负整数')
        return 快照

    @staticmethod
    def 物化追加批(事件列表:list)->tuple:
        '校验并深快照追加批，交回冻结的会话事件'
        try:
            批次=json值工具.快照json值(事件列表)
        except ValueError:
            raise TypeError('会话事件批含不能无损 JSON 序列化的数据') from None
        return tuple(会话事件.从原始(记录) for 记录 in 批次)
