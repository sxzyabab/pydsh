'把一条服务器条目挂成 mcp 客户端实例。连接逻辑全在 mcp 客户端，这里只转配置'
from ..mcp客户端 import 启动连接,解析重连策略
from .条目 import 转客户端配置

__all__=['挂载实例']


def 挂载实例(上下文,名,条目):
    '按条目起一条 mcp 客户端连接，返回 ready 与 dispose'
    配置=转客户端配置(名,条目)
    策略=解析重连策略(配置.get('reconnect'),f'mcp-manager（{名}）：reconnect')
    return 启动连接(上下文,配置,策略)
