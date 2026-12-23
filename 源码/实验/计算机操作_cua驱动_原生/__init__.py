from __future__ import annotations
import json,re,threading
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 复合类型字段
from ...计算机操作.计算机操作 import 计算机操作提供方名
from .异常 import 驱动错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['计算机操作_cua驱动_原生插件','配置']

配置=复合类型字段({})
工具名模式=re.compile(r'^[A-Za-z0-9_-]{1,64}\Z',re.ASCII)
指引=(
    'Cua Driver 原生计算机操作工具操作宿主桌面。先确定准确的应用程序和窗口，行动前取得该窗口的新快照。使用该快照中的 element_token，或其中截图的坐标。该窗口的新快照会让先前的 element_token 失效。target 与旧的 pid/window_id 字段二选一，不要同时使用。\n'
    '\n'
    '优先在后台完成。一次拒绝并不授权改到前台重试。动作之后用新状态核实所要求的结果；一次已送达的点击本身不能证明结果。取消之后先查看当前状态再重试，因为已经完成的输入不会回滚。其他会话和应用程序可能改变同一桌面。\n'
    '\n'
    '在 macOS 上，光标覆盖操作即使在截图和输入可用时也可能返回 facility_unavailable。'
)

def 解析目录(原始:object)->dict:
    '解析 SDK 列出的工具目录'
    if not isinstance(原始,dict) or not isinstance(原始.get('tools'),list):
        raise 驱动错误('Cua 驱动工具目录无效')
    工具表=[]
    for 工具 in 原始['tools']:
        if not isinstance(工具,dict) or not isinstance(工具.get('name'),str) or len(工具['name'])<1:
            raise 驱动错误('Cua 驱动工具目录无效')
        if not isinstance(工具.get('inputSchema'),dict):
            raise 驱动错误('Cua 驱动工具目录无效')
        工具项={'name':工具['name'],'inputSchema':工具['inputSchema']}
        if 工具.get('description') is not None:
            工具项['description']=工具['description']
        if 'outputSchema' in 工具:
            工具项['outputSchema']=工具['outputSchema']
        工具表.append(工具项)
    return {'tools':工具表}

class 计算机操作_cua驱动_原生插件:
    '启动失败回滚全部登记。发现失败则抛出'
    依赖=['computerUse','tools','systemPrompt']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记运行时；发现失败在副作用返回后抛出'
        上下文=自身.上下文
        在途=set()
        驱动箱={'驱动':None}
        就绪错误={'有':False,'错误':None}
        def 运行时寿命()->可调用:
            '先放登记再关原生'
            # 子插件负责发现工具；拆除时先等在途调用再关 SDK
            撤销=上下文.computerUse.登记(计算机操作提供方名('cua-driver-native'))
            def 应用子(插件上下文:object):
                '子插件拥有目录与工具'
                挂运行时(插件上下文,在途,驱动箱,就绪错误)
            子插件=上下文.启动插件({'name':'computer-use-cua-driver-native-runtime','inject':['tools','systemPrompt'],'apply':应用子})
            def 卸():
                '等在途、关 SDK、放登记。启动失败也继续关'
                for 事件 in list(在途):
                    事件.wait()
                驱动=驱动箱['驱动']
                if 驱动 is not None:
                    驱动.shutdown()
                    if hasattr(驱动,'uniffiDestroy'):
                        驱动.uniffiDestroy()
                if hasattr(子插件,'dispose'):
                    子插件.dispose()
                撤销()
            return 卸
        try:
            上下文.副作用(运行时寿命,'computer-use-cua-driver-native.runtime')
        except Exception as 错误:
            raise 错误#副作用自己会回滚拆除器
        if 就绪错误['有']:
            raise 就绪错误['错误']

def 挂运行时(插件上下文:object,在途:set,驱动箱:dict,就绪错误:dict):
    '导入 SDK、建运行时、发现工具'
    try:
        # 目录里的名字加上固定前缀后才登记；超格式或重名直接失败
        from cua_driver import CuaDriver
        活动=CuaDriver.create(None)
        驱动箱['驱动']=活动
        目录=解析目录(json.loads(活动.listToolsJson({})))
        公开名集=set()
        for 工具 in 目录['tools']:
            公开名='cua_driver_native__'+工具['name']
            if not 工具名模式.fullmatch(公开名):
                raise 驱动错误('Cua 驱动工具 "'+工具['name']+'" 超出支持的函数名格式')
            if 公开名 in 公开名集:
                raise 驱动错误('Cua 驱动目录中工具 "'+工具['name']+'" 出现了多次')
            公开名集.add(公开名)
            def 调用(参数:object,执行:object=None,原始名:str=工具['name'],活动驱动:object=活动)->object:
                '经原生 SDK 调工具'
                结果=活动驱动.callTool(原始名,json.dumps(参数,ensure_ascii=False),{})
                原文=结果['rawJson'] if isinstance(结果,dict) and 'rawJson' in 结果 else getattr(结果,'rawJson',None)
                return json.loads(原文)
            定义={'name':公开名,'description':工具.get('description') or '','parameters':工具['inputSchema'],'execute':调用}
            if 'outputSchema' in 工具:
                定义['output']=工具['outputSchema']
            插件上下文.tools.登记(定义)
        # 只有本提供方的工具计入在途，拆除时要等它们落地
        def 执行钩(派发对象:object,执行:object,下一:可调用)->object:
            '本提供方工具计入在途'
            if 执行.工具名 not in 公开名集:
                return 下一()
            完成=threading.Event()
            在途.add(完成)
            try:
                return 下一()
            finally:
                在途.discard(完成)
                完成.set()
        插件上下文.on('tools/execute',执行钩)
        插件上下文.systemPrompt.段落({'name':'computer-use:cua-driver-native','order':插件上下文.systemPrompt.获取段落顺序('TOOL_COMPUTER_USE'),'text':指引})
        return
    except Exception as 错误:
        就绪错误['有']=True
        就绪错误['错误']=错误
        raise 错误

default=计算机操作_cua驱动_原生插件
