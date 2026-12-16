'子智能体管理器的启动面：物化、发布、本地与外部启动'
import threading
import uuid
from ....内核.会话 import 会话标识
from .激活操作 import 激活智能体, 观察本地失败, 要求本地激活
from ..派生.描述符播种 import 附可续运行返回指引
from ..描述符.描述符 import 快照子智能体描述符
from ..描述符.名录 import 建立名录子体, 建立外部名录子体
from ..派生.深度 import 断言子智能体最大深度
from ..派生.子体 import (
    子体组合, 追加委托策略覆盖, 应用子体组合, 捕获委托策略覆盖, 子会话元数据,
    解析子智能体选项, 解析子深度,
)
from ..异常 import (
    子智能体能力不足, 子智能体已存在, 子智能体工作目录不可用, 子智能体无权,
)
from ..控制面.内部 import 是相邻智能体发消息工具
from .结构化 import 附着结构化运行时
from .管理器数据 import (
    本地创建, 物化输入, 物化中, 驻留激活,
    新门闩, 写入门闩, 读下, 会话序号, 失败消息,
)

__all__=['管理器启动面']

class 管理器启动面:
    '启动、物化与宣布'

    def 启动本地(自身,规格):
        '启动可续运行后台子体。初始收件箱接受后返回回执'
        #名字预留成败都释放；调用方投递才可以没有持久化
        预留=None
        释放持有=lambda: None
        try:
            请求=规格['request']
            父智能体=请求['parent']
            自身._断言准入(父智能体)
            预留=自身._预留名字(父智能体,自身._请求名(规格))
            if 规格['delivery']=='caller':
                持久化=自身._上下文.获取服务('sessionPersistence')
            else:
                持久化=自身._要求持久化()
            断言子智能体最大深度(请求['maxDepth'] if 'maxDepth' in 请求 else None)
            子标识=规格['childId'] if 'childId' in 规格 and 规格['childId'] is not None else 会话标识(str(uuid.uuid4()))
            自身._断言子标识可用(子标识)
            #描述符、当时的委托策略和绝对目录备齐后再进锁
            子深度=解析子深度(父智能体,请求['maxDepth'] if 'maxDepth' in 请求 else None)
            智能体选项=解析子智能体选项(父智能体,请求['agentOptions'] if 'agentOptions' in 请求 else None,子深度)
            描述符输入={'mode':'continuable','provider':规格['provider'],'label':规格['label']}
            if 'provider' in 智能体选项:
                描述符输入['agentProvider']=智能体选项['provider']
            if 'model' in 智能体选项:
                描述符输入['agentModel']=智能体选项['model']
            if 'reasoningEffort' in 智能体选项 and 智能体选项['reasoningEffort'] is not None:
                描述符输入['agentReasoningEffort']=智能体选项['reasoningEffort']
            if 'persona' in 请求 and 请求['persona'] is not None:
                描述符输入['persona']=请求['persona']
            if 'toolFilter' in 请求 and 请求['toolFilter'] is not None:
                描述符输入['toolFilter']=请求['toolFilter']
            描述符=快照子智能体描述符(描述符输入)
            委托策略=捕获委托策略覆盖(父智能体)
            释放持有=自身._持有所有权(父智能体,子标识)
            工作目录=自身._解析目录(请求)
            准备结果=自身._宿主.准备可续运行(规格['provider'],{
                'sessionId':子标识,
                'cwd':工作目录,
                'parent':父智能体,
            })
            #提供方返回后重新查准入，失败先放开持有再还名字
            自身._断言准入(父智能体)
            种子=准备结果['seed'] if isinstance(准备结果,dict) and 'seed' in 准备结果 else None
            def 临界():
                '锁内创建并接受初始提示'
                return 自身._锁内启动本地(规格,子标识,父智能体,工作目录,种子,智能体选项,描述符,委托策略,持久化,预留.名字)
            return 自身._锁.运行(子标识,临界)
        except BaseException:
            try:
                释放持有()
            finally:
                raise
        finally:
            if 预留 is not None:
                预留.释放()

    def _锁内启动本地(自身,规格,子标识,父智能体,工作目录,种子,智能体选项,描述符,委托策略,持久化,名字):
        '子锁内的本地启动。返回值含 childId 与 messageId'
        #预留 id 已在持久化里则拒绝，避免盖住旧会话
        请求=规格['request']
        自身._断言准入(父智能体)
        自身._断言子标识可用(子标识)
        持久观察=None
        if 'childId' in 规格 and 规格['childId'] is not None and 持久化 is not None:
            持久观察=持久化.观察(子标识)
        自身._断言准入(父智能体)
        自身._断言子标识可用(子标识)
        if 持久观察 is not None:
            raise 子智能体已存在('子智能体 "'+str(子标识)+'" 已经存在')
        #物化本地子，标准发消息工具才附上返回指引
        继承=0 if 种子 is None else len(种子)
        激活=自身._物化(物化输入(
            'local',子标识,父智能体,规格['provider'],规格['delivery'],
            本地创建(
                工作目录,种子,
                子会话元数据(父智能体,解析子深度(父智能体,请求['maxDepth'] if 'maxDepth' in 请求 else None),种子 is not None),
                继承,委托策略,描述符,
            ),
            智能体选项,
            子体组合(
                请求['persona'] if 'persona' in 请求 else None,
                请求['toolFilter'] if 'toolFilter' in 请求 else None,
            ),
            请求['outputSchema'] if 'outputSchema' in 请求 else None,
        ))
        孩子=要求本地激活(激活).句柄.智能体
        工具表=自身._上下文.获取服务('tools')
        定义=None if 工具表 is None else 工具表.获取('send_message',孩子)
        if 规格['delivery']!='caller' and 是相邻智能体发消息工具(定义):
            提示=附可续运行返回指引(父智能体.id,请求['prompt'])
        else:
            提示=请求['prompt']
        def 提交目录():
            '父目录记下这个可续运行子'
            建立名录子体(父智能体.session,孩子.session.header,描述符,名字)
        消息标识=自身._提交已物化(激活,提示,{'source':{'kind':'user'},'delivery':'queue'},父智能体,提交目录)
        return {**自身._回执(激活),'childId':子标识,'messageId':消息标识}

    def 启动外部(自身,规格):
        '在激活所有权下启动外部后端。返回回执'
        #父投递才占目录名；调用方投递带名字则拒绝
        父智能体=规格['request']['parent']
        预留=None
        建立的激活=None
        释放=lambda: None
        try:
            自身._断言准入(父智能体)
            if 规格['delivery']=='parent':
                预留=自身._预留名字(父智能体,自身._请求名(规格))
            elif 自身._请求名(规格) is not None:
                raise 子智能体能力不足(
                    '智能体名称需要已编目的子体；调用方交付的外部运行不会编目',
                )
            待定标识=会话标识(str(uuid.uuid4()))
            释放=自身._持有所有权(父智能体,待定标识)
            #物化外部跑；父投递时写入目录后再宣布
            try:
                工作目录=自身._解析目录(规格['request'])
                def 启动跑():
                    '把已解析目录交给提供方'
                    请求=dict(规格['request'])
                    请求['cwd']=工作目录
                    请求['label']=规格['label']
                    return 自身._宿主.启动外部(规格['provider'],请求)
                激活=自身._物化(物化输入(
                    'external',待定标识,父智能体,规格['provider'],规格['delivery'],
                    启动=启动跑,
                ))
                建立的激活=激活
                自身._断言准入(父智能体)
                自身._断言活父(父智能体,激活.子标识)
                if 预留 is not None:
                    建立外部名录子体(父智能体.session,激活.子标识,规格['label'],预留.名字)
                自身._宣布(激活)
            except BaseException as 错误:
                if 建立的激活 is not None:
                    try:
                        自身.拆除(建立的激活)
                    except BaseException as 清理错误:#回滚失败只记警告，原错继续抛
                        自身._上下文.日志.警告('subagent "'+str(建立的激活.子标识)+'" admission rollback failed: '+失败消息(清理错误))
                释放()
                raise 错误
            释放()
            return 自身._回执(激活)
        finally:
            if 预留 is not None:
                预留.释放()

    def _物化(自身,输入):
        '创建或恢复一个子智能体并发布其激活'
        自身._断言准入(输入.父智能体)
        谱系=自身._活谱系(输入.父智能体)
        父激活=自身._驻留.get(输入.父智能体.id)
        池=父激活.激活池 if 父激活 is not None else 自身._根池于(输入.父智能体)
        释放槽=池.预留(自身._最大活跃子体())#满了直接抛出
        落定=新门闩()
        物化=物化中(谱系,落定)
        自身._物化中.append(物化)
        try:
            激活=自身._跟踪物化(输入,谱系,池,释放槽)
        except BaseException:
            释放槽()
            if 物化 in 自身._物化中:
                自身._物化中.remove(物化)
            写入门闩(落定)
            raise
        if 物化 in 自身._物化中:
            自身._物化中.remove(物化)
        写入门闩(落定)
        return 激活

    def _跟踪物化(自身,输入,父谱系,池,释放槽):
        '把一次物化做到发布或回滚'
        if 输入.种类=='external':
            return 自身._物化外部(输入,父谱系,池,释放槽)
        return 自身._物化本地(输入,父谱系,池,释放槽)

    def _物化外部(自身,输入,父谱系,池,释放槽):
        '启动外部跑并发布激活'
        跑=输入.启动()
        子标识=跑.id
        try:
            自身._断言子标识可用(子标识)
        except BaseException:#占用时拆掉这次跑，拆失败不掩盖占用
            try:
                跑.销毁()
            except BaseException:
                pass
            raise
        return 自身._发布激活(输入,子标识,父谱系,池,释放槽,跑=跑)

    def _物化本地(自身,输入,父谱系,池,释放槽):
        '创建或恢复本地智能体并发布激活'
        #没有创建就是冷恢复；设置回调在句柄发布前写描述符
        创建=输入.创建
        结构化附件=None
        子标识=输入.子标识
        def 设置(子上下文,孩子):
            '未发布窗口：全新创建才追加描述符与委托策略'
            nonlocal 结构化附件
            if 创建 is not None:
                孩子.session.追加('subagent/descriptor',创建.描述符)
                追加委托策略覆盖(孩子.session,创建.委托策略)
                工作目录=子上下文.获取服务('workingDirectory')
                if 工作目录 is None:
                    raise 子智能体工作目录不可用('本地子智能体需要工作目录服务')
                工作目录.set(孩子,创建.工作目录,None)
            应用子体组合(子上下文,输入.父智能体,输入.组合)
            if 输入.输出模式 is not None:
                def 可以完成():
                    '没有未发布子，收件箱也空'
                    激活=自身._驻留.get(子标识)
                    拥有=0 if 激活 is None else len(激活.拥有的子)
                    return 拥有==0 and len(孩子.inbox.下一步队列)==0 and len(孩子.inbox.下一轮队列)==0
                结构化附件=附着结构化运行时(子上下文,输入.输出模式,可以完成)
        #创建或恢复句柄，输出起点取发布时的会话序号
        选项={'parentAgent':输入.父智能体,'agentOptions':输入.智能体选项,'setup':设置}
        if 创建 is None:
            选项['resumeSessionId']=子标识
            句柄=自身._所有者上下文.agents.恢复(选项)
        else:
            选项['sessionId']=子标识
            选项['meta']=创建.元数据
            选项['inheritedEventCount']=创建.继承事件数
            if 创建.种子 is not None:
                选项['seed']=创建.种子
            句柄=自身._所有者上下文.agents.创建(选项)
        return 自身._发布激活(
            输入,子标识,父谱系,池,释放槽,
            句柄=句柄,输出起点=会话序号(句柄.智能体.session),
            结构化=结构化附件,刷新门闩=新门闩(),
        )

    def _发布激活(自身,输入,子标识,父谱系,池,释放槽,跑=None,句柄=None,输出起点=None,结构化=None,刷新门闩=None):
        '登记激活、发开始边；失败则回滚未发布的激活'
        #先登记；父仍是精确活对象才发开始边
        父智能体=输入.父智能体
        观察者=自身._宿主.观察激活(输入.提供方,子标识,父智能体)
        种类=输入.种类
        成员=父谱系 if 种类=='external' else frozenset((句柄.智能体.id,*父谱系))
        投递=输入.投递 if 输入.投递 is not None else 'parent'
        激活=驻留激活(
            池,释放槽,子标识,父智能体,投递,新门闩(),种类,成员,观察者,
            None,set(),False,跑,句柄,输出起点,结构化,None,刷新门闩,
        )
        自身._驻留[子标识]=激活
        try:
            自身._断言准入(父智能体)
            if 自身._上下文.agents.获取(父智能体.id) is not 父智能体:
                raise 子智能体无权('子智能体的父体已不再活动')
            自身._取得所有权(父智能体,子标识)
            def 唤醒结算():
                '失败或收件箱变化时再看结算'
                自身._唤醒(激活)
            def 总线唤醒(派发对象,载荷):
                '收件箱事件把作用域载体绑在第一参'
                唤醒结算()
            if 激活.种类=='local':
                观察本地失败(激活,唤醒结算)
                孩子上下文=激活.句柄.智能体.ctx
                孩子上下文.监听('agent/inbox/inserted',总线唤醒)
                孩子上下文.监听('agent/inbox/claimed',总线唤醒)
                孩子上下文.监听('agent/inbox/discarded',总线唤醒)
            观察者.开始(激活智能体(激活))
        except BaseException as 错误:#未发布就失败时回滚，回滚失败不掩盖原错
            try:
                自身._回滚未发布(激活,错误)
            except BaseException:
                pass
            raise 错误
        return 激活

    def _宣布(自身,激活):
        '初始接受记下之后才开始结算观察'
        if 激活.已宣布:
            return
        激活.已宣布=True
        if 激活.种类=='local':
            自身._观察本地结算(激活)
        else:
            def 结束():
                '结果写完后关闭，不额外停止。失败只记警告'
                激活.运行句柄.result['完成'].wait()
                try:
                    自身._关闭(激活,lambda: 自身._完成拆除(激活,False))
                except BaseException as 错误:
                    自身._报告拆除失败(激活,错误)
            threading.Thread(target=结束,daemon=True).start()

    def _回滚未发布(自身,激活,错误):
        '释放还没发出开始边的激活'
        def 释放():
            '拆句柄、摘登记、拒绝结果'
            try:
                if 激活.种类=='local':
                    激活.句柄.拆除()
                else:
                    激活.运行句柄.销毁()
            except BaseException:#拆失败不挡住摘登记
                pass
            自身._驻留.pop(激活.子标识,None)
            激活.释放槽()
            自身._放开所有权(激活.子标识)
            写入门闩(激活.结果门,错误=错误)
        return 自身._关闭(激活,释放)

    def _回执(自身,激活):
        '能力绑在这一次激活上，不是以后同 id 的另一次。result 是门闩，调用方 wait 后读值或错误'
        return {'childId':激活.子标识,'result':激活.结果门,'dispose':lambda: 自身.拆除(激活)}
