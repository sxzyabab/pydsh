'ctx.modelDirectories：两条入口共用的每会话模型目录'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .异常 import 模型选择错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .目录 import 模型目录
    from .规格 import 选择规格
lazy from ...依赖.cordis import 服务
lazy from ...工具.值 import 带值弱映射
lazy from ...内核.智能体 import 模型选择工具,模型选择
lazy from ...内核.智能体_默认模型 import 模型选择记录
lazy from .代际目录 import 代际目录
lazy from .目录 import 模型目录

__all__=['模型目录解析器']


class 会话模型选择:
    '把一次模型选择提交写进内核会话。校验走 llm，安装走内核的选择箱'

    def __init__(自身,上下文:上下文,会话标识:object):
        '记下内核上下文与目标会话'
        自身.上下文=上下文
        自身.会话标识=会话标识

    def 提交选择(自身,选定:选择规格):
        '校验并写入这条会话的下一次请求选择。失败抛异常'
        智能体=自身.上下文.agents.获取(自身.会话标识)
        if 智能体 is None:
            raise 模型选择错误(
                'ui-model-selection: 会话 "'+str(自身.会话标识)+'" 没有活跃智能体')
        调用=选定.转字典()
        解析=自身.上下文.llm.解析调用配置(调用)
        力度=解析['reasoningEffort'] if 'reasoningEffort' in 解析 and 解析['reasoningEffort'] is not None else None
        选中=模型选择(解析['provider'],解析['model'],力度)
        智能体.session.追加('model/selection',选中.转字典())
        模型选择工具.选择持有(智能体).设(选中)
        try:
            自身.上下文.agentDefaultModel.保存选择(模型选择记录(选中.提供方,选中.模型,选中.推理力度))
        except (OSError,ValueError,TypeError) as 警告:
            自身.上下文.日志.警告(
                'ui-model-selection: 选定已生效但默认值未保存：'+str(警告))


class 模型目录解析器(服务):
    '按会话绑定找出那一份目录。未知会话直接失败'
    依赖=['sessions','agents','llm','agentDefaultModel','sessionProjections']

    def __init__(自身,上下文:上下文,配置:object=None):
        '挂到 modelDirectories，预拉共享目录，并听连接和 Host 变更'
        super().__init__(上下文,'modelDirectories')
        自身.目录表=带值弱映射()
        自身.目录账本=代际目录(上下文)
        try:
            自身.目录账本.加载()
        except Exception as 加载错误:
            上下文.日志.警告('ui-model-selection: 模型目录初次加载失败',加载错误)
        def 重连(*位置参数:object):
            '重连后清掉上一代目录，并作废各会话在飞的选定'
            自身.目录账本.重置世代()
            for 目录 in 自身.目录表.values:
                目录.重置连接()
        def 刷新(*位置参数:object):
            '适配器、设置或凭据变了就重载共享目录'
            自身.目录账本.刷新()
        上下文.监听('connection/reset',重连)
        上下文.监听('llm/adapters-updated',刷新)
        上下文.监听('settings/document-updated',刷新)
        上下文.监听('credentials/record-updated',刷新)
        上下文.监听('credentials/reference-updated',刷新)

    def 获取会话目录(自身,会话标识:object)->模型目录:
        '惰性造出这份会话的目录。作用域拆除时拆掉它'
        会话面=自身.ctx.sessions
        作用域=会话面.scope(会话标识)
        if 作用域 is None:
            raise 模型选择错误(
                'ui-model-selection: 会话 "'+str(会话标识)+'" 没有解析出作用域')
        绑定=会话面.binding(会话标识)
        if 绑定 is None:
            raise 模型选择错误(
                'ui-model-selection: 会话 "'+str(会话标识)+'" 没有解析出绑定')
        键=绑定.ctx
        已有=自身.目录表.get(键)
        if 已有 is not None:
            return 已有
        def 可用()->bool:
            '子智能体地址还在时，这场会话不能选模型'
            return 会话面.subagentAddress(会话标识) is None
        投影=绑定.session.projections.面('modelSelection')
        目录=模型目录(
            会话模型选择(自身.ctx,会话标识),
            可用,
            自身.目录账本,
            投影,
        )
        自身.目录表.set(键,目录)
        def 拆除目录():
            '会话作用域结束时拆掉这份目录'
            def 清():
                '拆除并从弱表删除'
                目录.拆除()
                自身.目录表.delete(键)
            return 清
        作用域.副作用(拆除目录,'ui-model-selection: session directory')
        return 目录
