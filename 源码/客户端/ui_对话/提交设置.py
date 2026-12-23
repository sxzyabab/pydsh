'忙碌时回车偏好，存在宿主用户设置文档里'
from __future__ import annotations

__all__=[
    '会话设置命名空间',
    '忙碌回车字段',
    '忙碌回车行为表',
    '默认忙碌回车行为',
    '会话设置工具',
]

会话设置命名空间='ui-conversation'
忙碌回车字段='busyEnter'
忙碌回车行为表=('queue','steer')
默认忙碌回车行为='queue'


class 会话设置工具:
    '会话设置文档的字段声明'

    @staticmethod
    def 字段()->dict:
        '耐久会话字段。busyEnter 只接受 queue 或 steer，缺省为 queue'
        return {
            忙碌回车字段:{
                '接受':忙碌回车行为表,
                '默认':默认忙碌回车行为,
            },
        }
