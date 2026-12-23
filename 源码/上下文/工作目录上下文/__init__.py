'把会话的工作目录作为必需的运行时上下文交给模型。目录本身归 workingDirectory 服务所有，本包只登记 working-directory:current 条目，并在每次组装前确保目录可用'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from ...基础设施.通用工具 import 紧凑json编码
from . import (
    异常,
)
from .异常 import 工作目录上下文错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话

__all__=['包名','工作目录上下文插件','工作目录上下文错误']

包名='@deepseek-ai/dsh-working-directory-context'
上下文名='working-directory:current'#上游 CONTEXT 常量；模型可见名称，不得改

class 工作目录上下文插件:
    '登记必需的当前目录上下文，并用最外层组装监听器保持它'
    依赖=['systemPrompt','workingDirectory']

    def __init__(自身,上下文:上下文):
        '记下上下文'
        自身.上下文=上下文

    def 初始化(自身):
        '登记上下文条目与组装监听器'
        上下文=自身.上下文

        #文本生成：目录条目与组装监听器共用同一句固定措辞
        def 生成上下文文本(会话:会话)->str:
            '模型读这句，措辞固定'
            return f'当前工作目录：{紧凑json编码(上下文.workingDirectory.取当前目录(会话))}。'

        def 生成目录文本(组装上下文:dict)->str:
            '没有智能体时不贡献文本'
            智能体=组装上下文['agent'] if 'agent' in 组装上下文 else None
            if 智能体 is None:
                return ''
            return 生成上下文文本(智能体.session)

        #组装监听：确保目录、放行其余瀑布，回来后覆盖或补回本条目
        def 处理组装(派发对象:object,_装配:object,上下文载荷:dict,下一步:可调用)->dict:
            '先确保目录，再让瀑布继续；回来后用已提交目录覆盖或补上当前目录上下文'
            智能体=上下文载荷['agent'] if 'agent' in 上下文载荷 else None
            if 智能体 is None:
                return 下一步()#不改组装
            上下文.workingDirectory.确保目录(智能体)#确保在后续监听器之前
            #上游在这一句之后还有 lifecycle.signal.throwIfAborted()，本仓没有中止信号，故不写
            装配=下一步()#其余瀑布
            文本=生成上下文文本(智能体.session)
            命中条目=None
            for 命中条目 in 装配['contexts']:
                if 命中条目['name']==上下文名:
                    break
            else:#瀑布拿掉了，或组装里没有这一条
                命中条目=None
            if 命中条目 is None:
                装配['contexts'].insert(0,{'name':上下文名,'text':文本,'interpolate':False})#被下游删掉后补回
            else:
                命中条目['text']=文本
                命中条目['interpolate']=False#路径按字面量
            return 装配

        #登记：必需条目在抑制运行时上下文时仍留下，监听器前置以抢在其余监听器之前确保目录
        上下文.systemPrompt.上下文({
            'name':上下文名,
            'order':上下文.systemPrompt.获取上下文顺序('WORKING_DIRECTORY'),
            'required':True,#抑制运行时上下文时仍应留下
            'interpolate':False,#路径按字面量，不插值
            'text':生成目录文本,
        })
        上下文.监听('system-prompt/assemble',处理组装,{'前置':True})#先确保目录再让后续监听器看见

default=工作目录上下文插件
