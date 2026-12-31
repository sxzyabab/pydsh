'词汇感知格式恢复后使用的已安装当前版本会话校验'
from __future__ import annotations
lazy from ...内核.会话 import (
    会话格式版本,
    会话,
    会话标识,
    已知会话事件类型,
)
lazy from ..会话格式 import 已发布v4头校验,已发布v4产物校验
lazy from .消息投影 import 当前会话消息投影表
lazy from .异常 import 当前版本格式错误

class 当前版本恢复工具:
    '当代头与产物的恢复与复核；两个静态方法是交给会话格式目录的恢复回调'

    @staticmethod
    def 断言已安装版本(会话头:dict):
        '已安装会话包的版本常量与 v4 编解码器各守一份，先拒掉对不上的头'
        版本=会话头['version']
        if 版本!=会话格式版本:
            raise 当前版本格式错误(
                f'已安装的会话格式是 v{会话格式版本}，实际得到 v{版本}',
            )

    @staticmethod
    def 恢复头(会话头:dict)->dict:
        '按 v4 契约校验逻辑头，再以脱离模式让已安装会话包复核一次'
        已发布v4头校验.断言(会话头)
        当前版本恢复工具.断言已安装版本(会话头)
        会话.从恢复(
            会话标识(会话头['id']),
            [],
            会话头,
            0,#拆离起点：头复核不带任何事件
            'detached',
        )
        return 会话头

    @staticmethod
    def 恢复产物(产物:dict)->dict:
        '恢复 v4 产物，再以脱离模式让已安装会话包复核整份产物'
        恢复结果=已发布v4产物校验.恢复(产物,已知会话事件类型)
        会话头=恢复结果['header']
        当前版本恢复工具.断言已安装版本(会话头)
        会话.从恢复(
            会话标识(会话头['id']),
            恢复结果['events'],
            会话头,
            恢复结果['inheritedEventCount'],
            'detached',
            当前会话消息投影表,
        )
        return 恢复结果
