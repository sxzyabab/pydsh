'计算机操作的 MCP 标准输入前端'
lazy from . import (
    异常,
    同意,
    投影,
    服务器,
    计算机操作_mcp,
)
lazy from .计算机操作_mcp import 计算机操作_mcp插件,协议配置

__all__=['计算机操作_mcp插件','协议配置']

default=计算机操作_mcp插件
