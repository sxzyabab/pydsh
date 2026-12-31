'计算机操作的 MCP 标准输入前端：向外部客户端提供接口说明、cua_run_code 与 cua_reset'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from os import makedirs as 递归创建目录
lazy from os.path import isabs as 是绝对路径
lazy from threading import Event as 事件,Lock as 锁,Thread as 线程
lazy from typing import TYPE_CHECKING as 仅类型检查,Literal
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...启动.命令行 import 命令,解析命令行,标准输入结束退出,内部流
lazy from . import (
    异常,
    同意,
    投影,
    服务器,
    计算机操作_mcp,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['计算机操作_mcp插件','协议配置']

class 协议配置(BaseModel):
    '同意模式和工作区。workspace 必填，consent 缺席时缺省 elicit'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    同意模式:Literal['allow','elicit']=Field('elicit',alias='consent',description='不经人确认就授予访问，还是逐次询问')
    工作区:str=Field(alias='workspace',min_length=1,description='程序启动目录，必须是绝对路径')

class 计算机操作_mcp插件:
    '帮助直接结束。接受调用后，等启动器就绪再在标准输入上提供 MCP'
    依赖=[
        'cmdlineArgs',
        'appReady',
        'appExit',
        'profileContext',
        'agents',
        'agentPresets',
        'tools',
        'systemPrompt',
        'attachments',
    ]
    Config=协议配置

    def __init__(自身,上下文:上下文,配置值:协议配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置值=自身.配置值
        就绪=上下文.获取服务('appReady')
        退出=上下文.获取服务('appExit')
        配置档=上下文.获取服务('profileContext')
        if 就绪 is None or 退出 is None or 配置档 is None:
            raise 异常.计算机操作协议错误('Computer Use MCP 需要 dsh 配置档启动器')
        命令名='dsh --profile '+配置档['name']
        程序=(命令()
            .设置程序名(命令名)
            .设置描述('经标准输入输出向 MCP 客户端提供 DeepSeek Harness 计算机操作。')
            .设置帮助选项('-h, --help','显示此帮助')
            .追加帮助文本('after','''
示例:
  '''+命令名+'''                          服务一个 MCP 客户端，直到它关闭标准输入
  DSH_CUA_CONSENT=allow '''+命令名+'''    不经人确认就授予应用程序访问
  DSH_CUA_WORKSPACE=/work '''+命令名+'''  程序从 /work 启动，并允许写到那里
'''))
        已接受=False

        def 动作():
            '解析成功才算接受这次调用。帮助不会进到这里'
            nonlocal 已接受
            已接受=True
        程序.设置动作(动作)
        解析命令行(上下文,程序)
        if not 已接受:
            return
        标准输入结束退出(上下文,'cua-mcp: stdin')
        停止=事件()
        状态锁=锁()
        已开始=False
        启动完=事件()
        服务器盒={}

        def 寿命()->可调用:
            '就绪之后准备目录并提供协议。副作用拆除时停服务器'
            def 就绪后():
                '就绪回调马上返回。创建智能体和读标准输入放到后台'
                nonlocal 已开始
                with 状态锁:
                    if 停止.is_set():
                        return
                    已开始=True

                def 启动():
                    '目录、智能体、传输按这个顺序。中途被拆则不再把启动失败当成进程失败'
                    try:
                        if 停止.is_set():
                            return
                        if not 是绝对路径(配置值.工作区):
                            raise 异常.计算机操作协议错误(
                                '工作区不是绝对目录。请把 DSH_CUA_WORKSPACE 设成绝对路径')
                        try:
                            递归创建目录(配置值.工作区,exist_ok=True)
                        except OSError as 错误:
                            raise 异常.计算机操作协议错误(
                                '工作区目录无法创建。请把 DSH_CUA_WORKSPACE 设成可写位置') from 错误
                        if 停止.is_set():
                            return
                        服务=服务器.创建服务器(上下文,服务器.服务器选项(
                            配置值.同意模式,配置值.工作区))
                        服务器盒['服务器']=服务
                        if 停止.is_set():
                            服务.停止()
                            return
                        服务.连接()
                    except Exception as 错误:
                        if not 停止.is_set():
                            内部流['stderr'].write(
                                'dsh: MCP startup failed: '+str(错误)+'\n')
                            内部流['stderr'].flush()
                            退出(1)
                    finally:
                        启动完.set()
                线程(target=启动,daemon=True).start()
            取消就绪=就绪.onReady(就绪后)

            def 卸():
                '先取消还没开始的就绪回调，再停已经起来的服务器'
                取消就绪()
                with 状态锁:
                    停止.set()
                    要等=已开始
                if 要等:
                    启动完.wait()
                if '服务器' in 服务器盒:
                    服务器盒['服务器'].停止()
            return 卸
        上下文.副作用(寿命,'cua-mcp: server')

default=计算机操作_mcp插件
