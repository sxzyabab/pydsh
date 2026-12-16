'ctx.modelDirectories：两条入口共用的每会话模型目录'
from .异常 import 模型选择错误

from ...依赖.cordis import 服务
from ...基础设施.通用工具 import 获取内部数据
from ...工具.值 import 带值弱映射
from ...内核.智能体 import 选择持有
from .代际目录 import 代际目录
from .目录 import 模型目录

__all__=['模型目录解析器']


class 会话模型选择:
    '把一次模型选择提交写进内核会话。校验走 llm，安装走内核的选择箱'

    def __init__(自身,上下文,会话标识):
        '记下内核上下文与目标会话'
        自身.上下文=上下文
        自身.会话标识=会话标识

    def selectModel(自身,载荷):
        '校验并写入这条会话的下一次请求选择。失败抛异常'
        智能体=自身.上下文.agents.获取(自身.会话标识)
        if 智能体 is None:
            raise 模型选择错误('ui-model-selection: session "'+str(自身.会话标识)+'" has no live agent')
        调用={'provider':载荷['provider'],'model':载荷['model']}
        if 载荷.get('reasoningEffort') is not None:
            调用['reasoningEffort']=载荷['reasoningEffort']
        解析=自身.上下文.llm.解析调用配置(调用)
        选中={'provider':解析['provider'],'model':解析['model']}
        if 解析.get('reasoningEffort') is not None:
            选中['reasoningEffort']=解析['reasoningEffort']
        智能体.session.追加('model/selection',选中)
        选择持有(智能体).设(选中)
        try:
            自身.上下文.agentDefaultModel.保存选择(选中)
        except (OSError,ValueError,TypeError) as 警告:
            自身.上下文.日志.警告('ui-model-selection: 选定已生效但默认值未保存：'+str(警告))

class 模型目录解析器(服务):
    '按会话绑定找出那一份目录。未知会话直接失败'
    依赖=['sessions','agents','llm','agentDefaultModel','sessionProjections']

    def __init__(自身,上下文,配置=None):
        '挂到 modelDirectories，预拉共享目录，并听连接和 Host 变更'
        super().__init__(上下文,'modelDirectories')
        自身.目录表=带值弱映射()
        自身.目录账本=代际目录(上下文)
        try:
            自身.目录账本.load()
        except Exception as 加载错误:
            上下文.日志.警告('ui-model-selection: 模型目录初次加载失败',加载错误)
        def 重连(*位置参数):
            '重连后清掉上一代目录，并作废各会话在飞的选定'
            自身.目录账本.resetGeneration()
            for 目录 in 自身.目录表.values:
                目录.resetConnected()
        def 刷新(*位置参数):
            '适配器、设置或凭据变了就重载共享目录'
            自身.目录账本.refresh()
        上下文.监听('llm/adapters-updated',刷新)
        上下文.监听('settings/document-updated',刷新)
        上下文.监听('credentials/record-updated',刷新)
        上下文.监听('credentials/reference-updated',刷新)

    def directoryFor(自身,会话标识):
        '惰性造出这份会话的目录。作用域拆除时拆掉它'
        会话面=自身.ctx.sessions
        作用域=会话面.scope(会话标识)
        if 作用域 is None:
            raise 模型选择错误('ui-model-selection: session "'+str(会话标识)+'" resolved no scope')
        绑定=会话面.binding(会话标识)
        if 绑定 is None:
            raise 模型选择错误('ui-model-selection: session "'+str(会话标识)+'" resolved no binding')
        键=绑定.ctx
        已有=自身.目录表.get(键)
        if 已有 is not None:
            return 已有
        def 可用():
            '子智能体地址还在时，这场会话不能选模型'
            return 会话面.subagentAddress(会话标识) is None
        def 是空白():
            '这场会话还没有第一条消息'
            快照=绑定.session.读快照()
            return 快照.还是空白
        投影=绑定.session.projections.面('modelSelection')
        目录=模型目录(
            会话模型选择(自身.ctx,会话标识),
            会话标识,
            可用,
            自身.目录账本,
            投影,
            是空白,
        )
        自身.目录表.set(键,目录)
        def 拆除目录():
            '会话作用域结束时拆掉这份目录'
            def 清():
                '拆除并从弱表删除'
                目录.dispose()
                自身.目录表.delete(键)
            return 清
        作用域.副作用(拆除目录,'ui-model-selection: session directory')
        return 目录
