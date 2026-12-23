'代码托管面板的宿主侧服务。按会话检查检出、登录、变更请求和工作树'
from __future__ import annotations
import json
import re
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from ....依赖.cordis import 服务
from ....依赖.工具 import 设置内部数据
from ....基础设施.通用工具 import 是否整值数
from ....工具.超时 import 定时器延迟上限毫秒
from ....内核.会话 import 插件记录工具
from ....内核.智能体循环 import 中止错误
from .git import 列出分支,检查检出,创建目录内git
from .差异 import 解析差异
from .本地差异 import 差异过大,查找分叉点,计算领先数,读取本地差异,读取本地文本
from .补丁缓存 import 补丁缓存
from .面板 import 会话面板,检查缺失工作树
from .状态 import 变更请求状态,变更请求状态域
from .类型 import 判断分支前缀合法,默认配置
from .工作树 import 工作树创建,工作树记录,工作树投影,判断位于其下,转成错误文本
from ...代码托管 import 变更请求键,托管失败,托管过大,托管已变
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.会话 import 会话,会话事件

__all__=['代码托管面板插件']

提交模式=re.compile(r'^(?:[a-f0-9]{40}|[a-f0-9]{64})$',re.I)


def 读取配置(配置值:object)->dict:
    '补上缺省并拒绝非法限额。分支前缀必须能构成合法分支名'
    配置结果=dict(默认配置)
    if isinstance(配置值,dict):
        配置结果.update(配置值)
    if not isinstance(配置结果['gitCommand'],str) or len(配置结果['gitCommand'].strip())==0:
        raise RuntimeError('forge-panel：gitCommand 不能为空')
    for 键名 in ('gitTimeoutMs','graceMs','maxOutputBytes','readinessTimeoutMs'):
        字段值=配置结果[键名]
        if not 是否整值数(字段值) or 字段值<=0 or 字段值>定时器延迟上限毫秒:
            raise RuntimeError('forge-panel：'+键名+' 必须是不大于 '+str(定时器延迟上限毫秒)+' 的正整数')
    for 键名 in ('maxBranches','maxDiffBytes','maxUntrackedFiles','maxCachedDiffBytes'):
        字段值=配置结果[键名]
        if not 是否整值数(字段值) or 字段值<=0:
            raise RuntimeError('forge-panel：'+键名+' 必须是正整数')
    if not 判断分支前缀合法(配置结果['worktreePrefix']):
        raise RuntimeError('forge-panel：worktreePrefix 必须能作为合法的 Git 分支名开头')
    return 配置结果


class 工作树已开始(RuntimeError):
    '会话已经开始，工作树不能再改'

class 动作头已变(RuntimeError):
    '确认过的 head 在写入前变了'


def 读取错误(失败:object)->差异过大|RuntimeError:
    '太大与本地差异过大同一处置，其余把 diff-failed 写进交给页面的消息'
    if isinstance(失败,托管过大):
        return 差异过大(失败.消息)
    return RuntimeError(失败.消息+' (forgePanel/diff-failed)')


def 转换动作错误(失败:object)->动作头已变|RuntimeError:
    'head 变了单独成类，其余把 action-failed 写进交给页面的消息'
    if isinstance(失败,托管已变):
        return 动作头已变(失败.消息+' (forgePanel/stale-head)')
    return RuntimeError(失败.消息+' (forgePanel/action-failed)')


class 配置模式:
    '供纤程在启动前调用的配置校验'
    def 校验数据(自身,数据:dict|None=None)->dict:
        '缺省补齐并拒绝非法配置'
        return 读取配置(数据)


class 代码托管面板插件(服务):
    '为界面提供一个会话的检出、变更请求、本地变更和工作树'
    依赖=[
        'forge','forgeSession','sessionProjections','workingDirectory','fs','subprocess',
        'sandbox','sandboxPolicy','agents',
    ]
    Config=配置模式()

    def __init__(自身,上下文:上下文,配置:object=None):
        '校验配置，登记 forgePanel，并在卸载时停掉面板和状态流'
        super().__init__(上下文,'forgePanel')
        自身.宿主=上下文
        自身.配置=读取配置(配置)
        自身.面板表={}
        自身.补丁=补丁缓存(自身.配置['maxCachedDiffBytes'])
        自身.状态枢纽=None
        自身.创建器=None
        设置内部数据(自身,服务.初始化,自身.初始化)

        def 停面板()->可调用:
            '卸下时拆掉每个面板'
            def 拆掉面板():
                '清空并等待每个面板的检查结束'
                面板=list(自身.面板表.values())
                自身.面板表.clear()
                for 面板项 in 面板:
                    面板项.拆除()
            return 拆掉面板

        上下文.副作用(停面板,'forge-panel: stop panels')

        def 停状态()->可调用:
            '卸下时停变更请求状态'
            def 拆掉状态():
                '枢纽还没建就不做'
                if 自身.状态枢纽 is not None:
                    自身.状态枢纽.拆除()
            return 拆掉状态

        上下文.副作用(停状态,'forge-panel: stop change request states')

    def 初始化(自身):
        '投影就绪之后才听收件箱、会话事件和工作树服务变化'
        def 登记投影(范围:object):
            '登记 forgeWorktree。拆除这个纤程时一起卸'
            范围.sessionProjections.登记(工作树投影)
        状态纤程=自身.ctx.依赖启动(['sessionProjections'],登记投影)
        状态纤程.等待()
        自身.创建器=工作树创建(自身.ctx,自身.配置['worktreePrefix'],自身._工作树变了)

        def 收件箱(派发对象:object,载荷:dict):
            '消息进入时，按工作树状态决定要不要暂留这一轮'
            自身._暂留轮次(载荷['agent'])

        def 会话事件(派发对象:object,会话:会话,事件:会话事件):
            '已有面板才观察这一条已提交事件'
            面板=自身.面板表.get(会话)
            if 面板 is not None:
                面板.观察(事件)

        def 服务变化(*参数:object):
            '工作树服务出现或离开时，每个面板重算能不能编辑'
            if 'worktrees' not in 参数:
                return
            for 面板 in list(自身.面板表.values()):
                面板.更新工作树()

        自身.ctx.监听('agent/inbox/inserted',收件箱)
        自身.ctx.监听('session/event',会话事件)
        自身.ctx.监听('internal/service',服务变化)

        def 排空()->可调用:
            '先停创建和恢复，再放投影'
            def 排空创建():
                '创建器的拆除器会取消并等待'
                if 自身.创建器 is not None:
                    自身.创建器.拆除()
                状态纤程.拆除()
            return 排空创建

        自身.ctx.副作用(排空,'forge-panel: drain before releasing state')

    def _工作树变了(自身,会话:会话):
        '创建或恢复的阶段变了，已打开的面板跟着发'
        面板=自身.面板表.get(会话)
        if 面板 is not None:
            面板.更新工作树()

    def 跟随(自身,会话:会话,信号:object):
        '先给当前面板状态，再给之后的状态'
        yield from 自身._面板(会话).跟随(信号)

    def 流出变更状态(自身,信号:object):
        '先给调用方能看见的已知状态，再给变化'
        访问=自身.ctx.get('remoteAccess')

        def 允许(标识:str)->bool:
            '没有访问控制时都允许'
            if 访问 is None:
                return True
            return 访问.是否允许({'kind':'session','id':标识})

        yield from 自身._状态枢纽().流出状态(允许,信号)

    def 读取分支列表(自身,会话:会话,信号:object)->dict:
        '当前检出能当基准的本地分支'
        return 列出分支(自身.宿主,自身.配置,会话,自身.宿主.workingDirectory.取当前目录(会话),自身.配置['maxBranches'],信号)

    def 跟踪(自身,会话:会话,网址:str,信号:object):
        '按网址绑定变更请求。没有提供方认领就拒绝'
        if 自身.宿主.forge.从网址找变更请求(网址) is None:
            raise RuntimeError('没有代码托管提供方认得这个变更请求网址 (forgePanel/unrecognized-url)')
        自身.宿主.forgeSession.跟踪(会话,网址)

    def 撤下(自身,会话:会话,网址:str,信号:object):
        '藏起这个会话上看得见的绑定'
        自身.宿主.forgeSession.隐藏(会话,网址)

    def 刷新(自身,会话:会话,信号:object):
        '重新检查已关注的会话。还没人关注则不动'
        面板=自身.面板表.get(会话)
        if 面板 is not None:
            面板.刷新()

    def 读取范围差异(自身,会话:会话,范围:dict,信号:object)->dict:
        '读当前目录所在检出的一个范围'
        检查=自身._检出(会话,信号)
        检出根=检查['checkout']['root']
        分叉=None
        if 范围['kind']=='branch':
            分叉=查找分叉点(创建目录内git(自身.宿主,自身.配置,会话,检出根,信号),检查,自身._工作树状态(会话)['created'])
        return 读取本地差异(自身.宿主,自身.配置,会话,检出根,分叉,范围,信号)

    def 读取范围文本(自身,会话:会话,范围:dict,路径:str,信号:object)->str:
        '读一个已变更文件的新侧文本'
        检查=自身._检出(会话,信号)
        return 读取本地文本(自身.宿主,自身.配置,会话,检查['checkout']['root'],范围,路径,信号)

    def 检查变更请求(自身,会话:会话,网址:str,头提交:str,信号:object)->dict:
        '打开检查列表时读完整检查。头提交对不上就拒绝'
        绑定=自身._绑定(会话,网址)
        结果=自身.宿主.forge.抓取检查(绑定['ref'],信号)
        自身._绑定(会话,网址)
        if isinstance(结果,托管失败):
            raise RuntimeError(结果.消息+' (forgePanel/checks-failed)')
        if 结果.get('headSha')!=头提交:
            raise RuntimeError('变更请求的 head 已改变；请刷新其状态 (forgePanel/stale-head)')
        return 结果

    def 读取变更差异(自身,会话:会话,网址:str,信号:object)->dict:
        '读变更请求在最新 head 上的差异。同一 head 和目标分支走内存缓存'
        绑定=自身._绑定(会话,网址)
        更新=绑定.get('update')
        if not isinstance(更新,dict) or 'snapshot' not in 更新:
            raise RuntimeError('还没有读过变更请求的状态 (forgePanel/diff-failed)')
        快照=更新['snapshot']
        头提交=快照['headSha']
        头分支=快照['headBranch']
        目标=快照['baseBranch']
        补丁键=变更请求键(绑定['ref'])
        版本=json.dumps([头提交,目标])
        补丁=自身.补丁.获取(补丁键,版本)
        if 补丁 is None:
            读到=自身.宿主.forge.差异(绑定['ref'],信号)
            if not isinstance(读到,str):
                raise 读取错误(读到)
            自身.补丁.放入(补丁键,版本,读到)
            补丁=读到
        文件=解析差异(补丁)
        领先=None
        try:
            领先=计算领先数(创建目录内git(自身.宿主,自身.配置,会话,自身.宿主.workingDirectory.取当前目录(会话),信号),头分支,头提交)
        except BaseException:
            领先=None
        网址表={}
        for 差异项 in 文件:
            网址表[差异项['path']]=自身.宿主.forge.文件网址(绑定['ref'],头提交,差异项['path'])
        return {'headSha':头提交,'files':文件,'localAhead':领先,'fileUrls':网址表}

    def 读取变更文件(自身,会话:会话,网址:str,提交:str,路径:str,信号:object)->str:
        '读变更请求仓库在某次提交上的文件文本'
        文本=自身.宿主.forge.文件文本(自身._绑定(会话,网址)['ref'],提交,路径,信号)
        if not isinstance(文本,str):
            raise 读取错误(文本)
        return 文本

    def 提交评审(自身,会话:会话,网址:str,请求:dict,信号:object)->object:
        '发表评论或完成评审'
        绑定=自身._绑定(会话,网址)
        if not isinstance(请求,dict) or not isinstance(请求.get('headSha'),str) or 提交模式.match(请求['headSha']) is None:
            raise RuntimeError('评审提交无效')
        if 请求.get('kind')=='comment':
            评论=[请求.get('comment')]
        else:
            评论=请求.get('comments') or []
        for 评论项 in 评论:
            if not isinstance(评论项,dict) or 评论项.get('path')=='' or not isinstance(评论项.get('body'),str) or 评论项['body'].strip()=='':
                raise RuntimeError('评审评论无效')
            if not isinstance(评论项.get('startLine'),int) or 评论项['startLine']<1:
                raise RuntimeError('评审评论无效')
            if not isinstance(评论项.get('endLine'),int) or 评论项['endLine']<评论项['startLine']:
                raise RuntimeError('评审评论无效')
        if 请求.get('kind')=='review' and 请求.get('event')!='approve' and (not isinstance(请求.get('body'),str) or 请求['body'].strip()=='') and len(评论)==0:
            raise RuntimeError('Empty review')
        return 自身.宿主.forge.提交评审(绑定['ref'],请求,信号)

    def 标为可评审(自身,会话:会话,网址:str,信号:object):
        '草稿改为可评审'
        失败=自身.宿主.forge.标为可评审(自身._绑定(会话,网址)['ref'],信号)
        if 失败 is not None:
            raise 转换动作错误(失败)

    def 合并变更(自身,会话:会话,网址:str,方式:str,头提交:str,信号:object):
        '头仍是确认过的提交时合并'
        失败=自身.宿主.forge.合并(自身._绑定(会话,网址)['ref'],{'method':方式,'headSha':头提交},信号)
        if 失败 is not None:
            raise 转换动作错误(失败)

    def 请求工作树(自身,会话:会话,起点:str|None,信号:object):
        '在第一条消息等待时创建工作树。空分支名拒绝'
        if 起点 is not None and len(起点)==0:
            raise RuntimeError('基分支名为空 (forgePanel/invalid-branch)')
        自身._可编辑工作树(会话)
        自身.创建器.清掉失败(会话)
        插件记录工具.追加插件记录(会话,工作树记录,{'action':'request','from':起点})
        自身.创建器.再查(会话)

    def 取消工作树(自身,会话:会话,信号:object):
        '撤回还没创建的请求。没有请求则不动'
        if 自身._可改工作树(会话)['request'] is None:
            return
        自身.创建器.清掉失败(会话)
        插件记录工具.追加插件记录(会话,工作树记录,{'action':'cancel'})
        自身.创建器.再查(会话)

    def 停止创建(自身,会话:会话,信号:object):
        '停掉消息正在等的那次创建。消息继续等'
        自身.创建器.停止(会话)

    def 重试工作树(自身,会话:会话,信号:object):
        '失败或停止后再试一次'
        if not 自身.创建器.重试(会话):
            raise RuntimeError('没有消息在等待对工作树再试一次 (forgePanel/not-waiting)')

    def 恢复工作树(自身,会话:会话,信号:object):
        '在原来的目录重新检出已记录的工作树'
        创建记录=自身._读取创建记录(会话)
        工作树=自身.宿主.get('worktrees')
        if 工作树 is None:
            raise RuntimeError('没有挂载工作树服务 (forgePanel/worktrees-unavailable)')

        def 工作(智能体:object,工作信号:object):
            '在维护任务里恢复'
            操作信号=工作信号

            def 可用(检查信号:object)->bool:
                '目录已经能用就不必再检出'
                return 检查缺失工作树(自身.宿主,自身.配置,会话,自身._工作树状态(会话),创建记录['path'],检查信号) is None

            try:
                自身.创建器.恢复(智能体,工作树,创建记录,操作信号,lambda:自身.面板表.get(会话) and 自身.面板表[会话].标记恢复完成(),可用)
            except BaseException as 错误:
                raise RuntimeError(转成错误文本(错误)+' (forgePanel/restore-failed)') from 错误

        自身._维护(会话,工作)
        面板=自身.面板表.get(会话)
        if 面板 is not None:
            面板.重新检查()

    def 在项目继续(自身,会话:会话,信号:object):
        '离开创建的工作树，回到源检出'
        创建记录=自身._读取创建记录(会话)

        def 工作(智能体:object,工作信号:object):
            '在维护任务里改工作目录'
            自身.宿主.workingDirectory.切换目录(智能体,创建记录['repositoryRoot'])

        自身._维护(会话,工作)

    def _暂留轮次(自身,智能体:object):
        '请求的工作树还不存在，或所在工作树可能缺失时，暂留这一轮'
        会话=智能体.session
        状态=自身._工作树状态(会话)
        if 状态['request'] is not None and 状态['created'] is None and not 状态['locked']:
            自身.创建器.暂留创建(智能体)
        elif 状态['created'] is not None and 判断位于其下(状态['created']['path'],自身.宿主.workingDirectory.取当前目录(会话)):
            自身.创建器.暂留恢复(智能体,lambda 检查信号:自身._检查是否缺失(会话,检查信号))

    def _检查是否缺失(自身,会话:会话,信号:object)->dict|None:
        '检查所在工作树是否还在。检查期间目录变了就当没缺失'
        目录=自身.宿主.workingDirectory.取当前目录(会话)
        面板=自身.面板表.get(会话)
        if 面板 is None:
            缺失=检查缺失工作树(自身.宿主,自身.配置,会话,自身._工作树状态(会话),目录,信号)
        else:
            缺失=面板.检查缺失(信号)
        if 自身.宿主.workingDirectory.取当前目录(会话)!=目录:
            return None
        return 缺失

    def _检出(自身,会话:会话,信号:object)->dict:
        '当前目录所在的检出。不在检出里就拒绝'
        检查=检查检出(自身.宿主,自身.配置,会话,自身.宿主.workingDirectory.取当前目录(会话),信号)
        if 检查 is None:
            raise RuntimeError('会话目录不在 Git 检出之内 (forgePanel/not-a-checkout)')
        return 检查

    def _绑定(自身,会话:会话,网址:str)->dict:
        '这个会话上看得到、且有提供方的绑定'
        for 条目 in 自身.宿主.forgeSession.变更请求(会话):
            if 条目.get('url')==网址 and 条目.get('ref') is not None:
                return 条目
        raise RuntimeError('变更请求没有绑定到这个会话，或没有提供方在服务它 (forgePanel/not-bound)')

    def _工作树状态(自身,会话:会话)->dict:
        'forgeWorktree 投影的主机状态'
        return 自身.ctx.sessionProjections.状态(会话,'forgeWorktree')

    def _可编辑工作树(自身,会话:会话)->dict:
        '没有工作树服务就不能请求'
        if 自身.宿主.get('worktrees') is None:
            raise RuntimeError('没有挂载工作树服务 (forgePanel/worktrees-unavailable)')
        return 自身._可改工作树(会话)

    def _可改工作树(自身,会话:会话)->dict:
        '还没开始、还没创建、也没有尝试在跑，请求才还能改'
        状态=自身._工作树状态(会话)
        if 状态['locked'] or 状态['created'] is not None:
            raise 工作树已开始('会话已经开始，工作树不能再改')
        if 自身.创建器.读取进行中(会话) is not None:
            raise RuntimeError('工作树正在创建 (forgePanel/session-busy)')
        return 状态

    def _读取创建记录(自身,会话:会话)->dict:
        '已经创建的工作树。没有就拒绝'
        创建记录=自身._工作树状态(会话)['created']
        if 创建记录 is None:
            raise RuntimeError('会话没有已创建的工作树 (forgePanel/no-worktree)')
        return 创建记录

    def _维护(自身,会话:会话,工作:可调用):
        '优先在等待恢复的暂留里做。否则自己开一次维护任务'
        持有=自身.创建器.接手维护(会话,工作)
        if 持有 is not None:
            持有['门'].wait()#等这次维护结束
            if 持有['错误'] is not None:
                错误=持有['错误']
                if isinstance(错误,BaseException):
                    raise 错误
                raise RuntimeError(str(错误))
            return
        智能体=自身.宿主.agents.获取(会话.id)
        if 智能体 is None:
            raise RuntimeError('会话尚未加载 (forgePanel/session-busy)')
        try:
            智能体.执行维护(lambda 维护信号:工作(智能体,维护信号))
        except BaseException as 错误:
            raise RuntimeError('会话正忙 (forgePanel/session-busy)') from 错误

    def _状态枢纽(自身)->变更请求状态:
        '第一条状态流才打开存储。缺服务就失败'
        if 自身.状态枢纽 is not None:
            return 自身.状态枢纽
        查询=自身.宿主.get('sessionQuery')
        缓存=自身.宿主.get('sessionProjectionCache')
        存储=自身.宿主.get('storageDomain')
        会话存储=自身.宿主.get('sessions')
        if 查询 is None or 缓存 is None or 存储 is None or 会话存储 is None:
            raise RuntimeError('forge-panel：变更请求状态需要 sessionQuery、sessionProjectionCache、storageDomain 和 sessions 服务')

        def 可见网址(会话:会话)->list:
            '这个会话上还看得见的绑定网址'
            return [条目['url'] for 条目 in 自身.宿主.forgeSession.变更请求(会话)]

        def 列出会话(信号:object)->list:
            '已加载的用现场绑定，其余用缓存摘要'
            列出=查询.列出会话(信号)
            结果=[]
            for 记录 in 列出:
                记录头=记录.会话头
                活会话=会话存储.获取(记录头['id'])
                if 活会话 is not None:
                    结果.append({'id':记录头['id'],'urls':可见网址(活会话)})
                    continue
                快照=缓存.缓存快照(记录头,['forgeChangeRequests'])
                绑定=None
                if isinstance(快照,dict):
                    字段值=快照.get('values')
                    if isinstance(字段值,dict) and 'forgeChangeRequests' in 字段值:
                        绑定=字段值['forgeChangeRequests']
                if 绑定 is None:
                    结果.append({'id':记录头['id'],'urls':None})
                else:
                    结果.append({'id':记录头['id'],'urls':[绑定项['url'] for 绑定项 in 绑定 if not 绑定项.get('dismissed')]})
            return 结果

        def 绑定变化(收听:可调用)->可调用:
            '已加载会话的绑定变了就通知'
            def 监听(会话:会话,投影键:str,投影值:object,序号:object):
                '只关心变更请求投影'
                if 投影键=='forgeChangeRequests':
                    收听(会话.id,可见网址(会话))
            return 自身.ctx.sessionProjections.变更时(监听)

        def 打开()->dict:
            '打开这一轮的存储域'
            打开的域=存储.open(变更请求状态域)
            return {'table':打开的域.states,'close':打开的域.close}

        def 报告(错误:object,前缀:str='forge-panel: 写入变更请求状态失败'):
            '失败留在日志里，内存状态还在。前缀由调用方给出它当时在做什么'
            自身.ctx.日志.警告(前缀,错误)

        自身.状态枢纽=变更请求状态({
            'sessions':列出会话,
            'onBindings':绑定变化,
            'refOf':自身.宿主.forge.从网址找变更请求,
            'watch':自身.宿主.forge.监视,
            'open':打开,
            'report':报告,
        })
        return 自身.状态枢纽

    def _面板(自身,会话:会话)->会话面板:
        '没有就建。最后一个关注方离开时拆掉'
        现有面板=自身.面板表.get(会话)
        if 现有面板 is not None:
            return 现有面板

        盒子={}

        def 空闲():
            '最后一个关注方离开。期间新建的面板留着'
            面板=盒子.get('面板')
            if 自身.面板表.get(会话) is not 面板:
                return
            自身.面板表.pop(会话,None)
            面板.拆除()

        建出=会话面板(自身.宿主,自身.配置,会话,自身.创建器,空闲)
        盒子['面板']=建出
        自身.面板表[会话]=建出
        return 建出

default=代码托管面板插件
