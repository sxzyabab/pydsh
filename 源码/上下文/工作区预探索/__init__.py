'''工作区预探索：会话开场时按 .pydsh/preexplore/会话初始探索.json 替模型跑一遍只读工具。

与 上下文/工作区根目录上下文 的分工：那个包每次组装列一层目录并靠运行时上下文快照去重；
本包只做开场一次，调用内容由工作区文件决定，装的是模型猜不出来的仓库知识。

执行走 工具运行时.执行 的四站，只取回线值，不写 tool/call 与 tool/result：派生消息会把
tool/result 投影成 tool 角色消息，而它前面没有承载 tool-call 块的 assistant 消息，
这样的请求会被提供方拒绝。结果折成一条 user 消息追加进首步，来源 kind 与 tool 无关。
'''
from __future__ import annotations
import json,os
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from ...文件系统.文件系统 import 文件系统错误,解析选项
from ...模型后端.llm import 消息工具
from ..智能体命令 import 渲染
from . import 异常,配置
from .异常 import 探索配置错误,探索调用错误
from .配置 import 预探索配置
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.作用域 import 作用域载体

__all__=['包名','工作区预探索插件','工作区预探索错误','探索配置错误','探索调用错误']

包名='@deepseek-ai/dsh-workspace-preexplore'
来源种类='workspace-preexplore'#消息来源标签，恢复时按它判重
说明文本=(
    '以下是系统在本次会话开始时替你执行的只读探索，不是你自己的工具调用。'
    '结果可能已经过时；需要最新内容时请自己重新调用工具，不要依赖这里的内容。'
)

class 工作区预探索插件:
    '在首步之前读工作区配置、跑只读工具，并把结果作为一条用户消息交给模型'
    依赖=['agents','tools','fs','workingDirectory']
    Config=预探索配置

    def __init__(自身,上下文:上下文,配置值:预探索配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记前置的首步监听器'
        自身.上下文.监听('agent/pre-step',自身._预步骤,{'前置':True})

    def _预步骤(自身,派发对象:作用域载体,载荷:dict,下一步:可调用)->dict:
        '''只在本会话首步、且表面上还没有本包消息时注入。

        探索必须在 `下一步()` 之前跑完：内层会让本步完成组装与准入，其间工具的世代可能切换，
        `tools` 在那段窗口里快照为空；等 `下一步()` 返回后再读它会撞上「尚未激活」。
        '''
        if 载荷['step']!=1:
            return 下一步()
        智能体=载荷['agent']
        if 自身._已有消息(智能体):
            return 下一步()
        try:
            正文=自身._跑探索(智能体)
        except 工作区预探索错误 as 错误:
            正文='（预探索配置有问题，本次未执行：'+str(错误)+'）'#配置错不打断首步，写进消息让人看见
        决定=下一步()
        if 正文 is None or 决定['kind']=='reject':
            return 决定
        结果=dict(决定)
        已有=决定['messages'] if 'messages' in 决定 and 决定['messages'] is not None else []
        结果['messages']=list(已有)+[自身._组装消息(正文)]
        return 结果

    @staticmethod
    def _已有消息(智能体:object)->bool:
        '表面上已有本包消息说明这是恢复或续跑，不再跑一遍'
        for 序号 in 智能体.session.surface.nodes:
            事件=智能体.session.events[序号]
            if 事件.类型!='user/message':
                continue
            来源=事件.数据['source'] if 'source' in 事件.数据 else None
            if isinstance(来源,dict) and 来源['kind']==来源种类:
                return True
        return False

    def _跑探索(自身,智能体:object)->str|None:
        '读配置并逐条执行。没有配置文件、没有可执行项，或全部无输出时给 None'
        工作目录=自身.上下文.workingDirectory.取当前目录(智能体.session)
        调用列表=自身._读配置(工作目录)
        if 调用列表 is None or len(调用列表)==0:
            return None
        上限条数=自身.配置值.最大调用数
        上限字节=自身.配置值.最大总字节
        片段列表=[]
        已用字节=0
        已跑条数=0
        for 调用 in 调用列表:
            if 已跑条数>=上限条数:
                片段列表.append('（已到调用条数上限，后续 '+str(len(调用列表)-已跑条数)+' 条未执行）')
                break
            片段=自身._跑一条(智能体,调用,已跑条数+1)
            已跑条数+=1
            剩余=上限字节-已用字节
            if 剩余<=0:
                片段列表.append('（已到总字节上限，后续调用未执行）')
                break
            #按 UTF-8 字节截断，不切断多字节字符
            编码=片段.encode('utf-8')
            if len(编码)>剩余:
                片段=编码[:剩余].decode('utf-8',errors='ignore')+'\n（截断）'
                已用字节=上限字节
            else:
                已用字节+=len(编码)
            片段列表.append(片段)
        if len(片段列表)==0:
            return None
        return '\n\n'.join(片段列表)

    def _读配置(自身,工作目录:str)->list|None:
        '读工作区配置文件。文件不存在是正常状态，形状非法才失败'
        相对路径=配置.配置文件相对路径
        try:
            目标=自身.上下文.fs.解析(os.path.join(工作目录,相对路径),解析选项(工作目录))
            文本=自身.上下文.fs.读取文本(目标)
        except 文件系统错误:
            return None
        try:
            原始=json.loads(文本)
        except ValueError as 错误:
            raise 探索配置错误(相对路径+' 不是合法 JSON：'+str(错误)) from None
        if not isinstance(原始,list):
            raise 探索配置错误(相对路径+' 的顶层必须是数组')
        调用列表=[]
        for 下标,项 in enumerate(原始):
            位置=相对路径+' 第 '+str(下标+1)+' 项'
            if not isinstance(项,dict) or 'name' not in 项:
                raise 探索配置错误(位置+' 必须是带 name 的对象')
            工具名=项['name']
            if not isinstance(工具名,str) or 工具名 not in 配置.只读工具名单:
                raise 探索调用错误(
                    位置+' 的工具 '+repr(工具名)+' 不在只读名单里；允许：'
                    +', '.join(sorted(配置.只读工具名单)))
            原始参数=项['arguments'] if 'arguments' in 项 else {}
            if isinstance(原始参数,str):
                try:
                    原始参数=json.loads(原始参数)
                except ValueError as 错误:
                    raise 探索配置错误(位置+' 的 arguments 不是合法 JSON：'+str(错误)) from None
            if not isinstance(原始参数,dict):
                raise 探索配置错误(位置+' 的 arguments 必须是对象或 JSON 文本')
            调用列表.append((工具名,原始参数))
        return 调用列表

    def _跑一条(自身,智能体:object,调用:tuple,序号:int)->str:
        '跑一条调用。失败折成一行说明，不中断其余'
        工具名,参数=调用
        标题='### '+工具名+' '+json.dumps(参数,ensure_ascii=False,separators=(',',':'))
        if 自身.上下文.tools.获取(工具名,智能体) is None:
            return 标题+'\n（工具当前不可用，已跳过）'
        try:
            线值=自身.上下文.tools.执行({
                'callId':'preexplore-'+str(序号),
                'name':工具名,
                'arguments':参数,
                'agent':智能体,
            })
        except Exception as 错误:
            return 标题+'\n（执行失败：'+str(错误)+'）'
        if 线值['isError']:
            错误=线值['error'] if 'error' in 线值 else None
            说明=错误['message'] if isinstance(错误,dict) and 'message' in 错误 else 取正文(线值['content'])
            return 标题+'\n（执行失败：'+说明+'）'
        return 标题+'\n'+取正文(线值['content'])

    @staticmethod
    def _组装消息(正文:str)->dict:
        '包成一条用户消息。正文里的收尾标记必须转义，否则工具输出会被当成框架指令'
        文本='\n'.join([
            渲染.系统提醒开,
            说明文本,
            '',
            正文.replace(渲染.系统提醒闭,'<\\/system-reminder>'),
            渲染.系统提醒闭,
        ])
        return 消息工具.创建用户消息({
            'content':[{'type':'text','text':文本}],
            'source':{'kind':来源种类,'form':'snapshot'},
        })


def 取正文(内容块列表:list)->str:
    '把工具结果的内容块拼成文本，非文本块写成占位'
    片段=[]
    for 块 in 内容块列表:
        if isinstance(块,dict) and 块['type']=='text':
            片段.append(块['text'])
        else:
            种类=块['type'] if isinstance(块,dict) and 'type' in 块 else type(块).__name__
            片段.append('（'+str(种类)+' 内容已省略）')
    return '\n'.join(片段)


default=工作区预探索插件#Cordis 默认导出槽
