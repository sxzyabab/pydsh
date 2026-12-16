'共享 Team 任务板的命令、授权与派生视图'
from ..异常 import 团队目标不存在,团队参数非法,团队状态不允许,团队未启用,团队身份不足
from .任务图 import 断言任务图候选
from .任务视图 import 任务就绪,投影任务视图
from .任务 import 团队任务,任务从载荷,任务到载荷
from ..投影.谱系 import 解析成员,成员名
from ..支撑.类型 import 团队标识,团队任务标识
from ..支撑.校验 import 必填文本,写入范围

__all__=['团队任务板']

标题长度上限=200
详情长度上限=16_384


def _任务载荷(领队,任务):
    '一条 team/task 事件的当前版本载荷'
    return {'version':2,'teamId':团队标识(领队.id),'task':任务到载荷(任务)}


class 团队任务板:
    '拥有 Team 任务上限、授权、状态转换与派生视图'

    def __init__(自身,上下文,日志,最大任务数):
        '记下上下文、日志与任务上限'
        自身.ctx=上下文
        自身._日志=日志
        自身._最大任务数=最大任务数

    def _状态(自身,领队):
        '读这一队权威状态；开关关着时任务板不可用'
        原始=自身._日志.状态(领队)
        if 原始.get('enabled') is not True:
            raise 团队未启用('本会话未开启 Agent Teams，任务板不可用')
        return {**原始,'tasks':[任务从载荷(项) for 项 in 原始['tasks']]}

    def 创建(自身,调用方,领队,请求):
        '在 Lead 日志中创建一条无主待办，返回版本一的任务视图'

        def 操作():
            '创建事务'
            #活动任务到顶，或这条 id 已经存在，就拒绝
            状态=自身._状态(领队)
            活动数=sum(1 for 任务 in 状态['tasks'] if not 任务.是删除())
            if 活动数>=自身._最大任务数:
                raise 团队状态不允许(f'已达任务上限 {自身._最大任务数}')
            标识=团队任务标识(f'task-{状态["nextTaskNumber"]}')
            if any(任务.id==标识 for 任务 in 状态['tasks']):
                raise 团队状态不允许('任务 id 空间已耗尽')
            #新任务修订为 1、pending、无主，依赖和写范围先规范化
            任务=团队任务(
                id=标识,
                revision=1,
                subject=必填文本(请求['subject'],'subject',标题长度上限),
                description=必填文本(请求['description'],'description',详情长度上限),
                status='pending',
                blockedBy=tuple(自身._依赖(请求.get('blockedBy',[]),状态)),
                writeScopes=tuple(自身._规范化写范围(请求.get('writeScopes',[]))),
            )
            自身._断言任务图(状态,任务)
            自身._日志.追加并刷新(领队,'team/task',_任务载荷(领队,任务),任务.id)
            return 投影任务视图(状态,任务)

        return 自身._日志.事务(领队.id,操作)

    def 获取(自身,领队,标识):
        '返回一条任务，含已删除的墓碑'
        状态=自身._状态(领队)
        命中=next((任务 for 任务 in 状态['tasks'] if 任务.id==标识),None)
        if 命中 is None:
            raise 团队目标不存在(f'团队任务 {标识!r} 不存在')
        return 投影任务视图(状态,命中)

    def 列表(自身,领队):
        '按数字创建顺序列出当前未删除任务'
        状态=自身._状态(领队)
        return [投影任务视图(状态,任务) for 任务 in 状态['tasks'] if not 任务.是删除()]

    def 更新(自身,调用方,领队,请求):
        'compare-and-set 一次已授权的任务状态转换'

        def 操作():
            '更新事务'
            #任务必须还在，修订对上，且不是墓碑
            状态=自身._状态(领队)
            当前=next((任务 for 任务 in 状态['tasks'] if 任务.id==请求['taskId']),None)
            if 当前 is None:
                raise 团队目标不存在(f'团队任务 {请求["taskId"]!r} 不存在')
            if 当前.revision!=请求['expectedRevision']:
                raise 团队状态不允许(
                    f'团队任务 {当前.id!r} 的修订已过期：请求 {请求["expectedRevision"]}，'
                    f'当前 {当前.revision}；请重新读取后再试')
            if 当前.是删除():
                raise 团队状态不允许(f'团队任务 {当前.id!r} 已删除')
            #通过授权后修订加一，再写入日志
            授权=授权检查(调用方,领队,当前)
            下一=自身._下一快照(授权,状态,当前,请求)
            任务=下一.改(revision=当前.revision+1)
            自身._断言任务图(状态,任务)
            自身._日志.追加并刷新(领队,'team/task',_任务载荷(领队,任务),任务.id)
            return 投影任务视图(状态,任务)

        return 自身._日志.事务(领队.id,操作)

    def _下一快照(自身,授权,状态,当前,请求):
        '按动作算出下一份快照；revision 由调用方在最后补'
        动作=请求['action']
        if 动作=='claim':
            return 自身._认领(授权.调用方,状态,当前)
        处理器=自身._需要所有者(动作)
        if 处理器 is not None:
            授权.断言所有者()
            return 处理器(状态,当前,请求)
        if 动作=='reassign':
            return 自身._改派(授权,状态,当前,请求)
        if 动作=='delete':
            授权.断言所有者()
            return 自身._删除(状态,当前)
        raise 团队参数非法(f'不支持的任务动作 {动作!r}')

    def _需要所有者(自身,动作):
        '需要所有者授权的动作，各返回自己的处理函数；不需要的返回 None'
        return {
            'release':自身._释放,
            'edit':自身._编辑,
            'set_dependencies':自身._设依赖,
            'complete':自身._完成,
            'reopen':自身._重开,
        }.get(动作)

    def _释放(自身,状态,当前,请求):
        '放手一条进行中的任务'
        if 当前.status!='in_progress':
            raise 团队状态不允许('只有进行中的任务可以放手')
        return 当前.去所有者().改(status='pending')

    def _完成(自身,状态,当前,请求):
        '把进行中的任务标为完成'
        if 当前.status!='in_progress':
            raise 团队状态不允许('只有进行中的任务可以完成')
        return 当前.改(status='completed')

    def _重开(自身,状态,当前,请求):
        '把已完成的任务重新打开'
        if 当前.status!='completed':
            raise 团队状态不允许('只有已完成的任务可以重开')
        return 当前.去所有者().改(status='pending')

    def _设依赖(自身,状态,当前,请求):
        '整体替换阻塞关系'
        if 'blockedBy' not in 请求:
            raise 团队参数非法('set_dependencies 需要给出 blocked_by')
        return 当前.改(blockedBy=tuple(自身._依赖(请求['blockedBy'],状态,当前.id)))

    def _编辑(自身,状态,当前,请求):
        '编辑标题、详情或写范围'
        改过的={}
        if 'subject' in 请求:
            改过的['subject']=必填文本(请求['subject'],'subject',标题长度上限)
        if 'description' in 请求:
            改过的['description']=必填文本(请求['description'],'description',详情长度上限)
        if 'writeScopes' in 请求:
            改过的['writeScopes']=tuple(自身._规范化写范围(请求['writeScopes']))
        if not 改过的:
            raise 团队参数非法('编辑任务至少要改标题、详情或写范围')
        return 当前.改(**改过的)

    def _认领(自身,调用方,状态,当前):
        '认领一条就绪的 pending 任务'
        if 当前.ownerId is not None and 当前.ownerId!=调用方.id:
            raise 团队状态不允许(f'团队任务 {当前.id!r} 已被其他成员持有')
        if 当前.status!='pending' or not 任务就绪(状态,当前):
            raise 团队状态不允许(f'团队任务 {当前.id!r} 尚未就绪，不能认领')
        名字=成员名(自身.ctx,调用方)
        下一=当前.去所有者().改(status='in_progress',ownerId=调用方.id)
        if 名字!=调用方.id:
            下一=下一.改(ownerName=名字)
        return 下一

    def _改派(自身,授权,状态,当前,请求):
        'Lead 改派或清空 owner'
        if not 授权.是领导:
            raise 团队身份不足('只有 Team Lead 可以改派任务')
        if 当前.status not in ('pending','in_progress'):
            raise 团队状态不允许('只有待办或进行中的任务可以改派')
        if 请求.get('owner') is None:
            return 当前.去所有者().改(status='pending')
        if not 任务就绪(状态,当前):
            raise 团队状态不允许(f'团队任务 {当前.id!r} 尚未就绪')
        受派=解析成员(自身.ctx,授权.领队,请求['owner'])
        下一=当前.去所有者().改(status='in_progress',ownerId=受派.标识)
        if 受派.名字!=受派.标识:
            下一=下一.改(ownerName=受派.名字)
        return 下一

    def _删除(自身,状态,当前):
        '删除不被任何活动任务阻塞引用的任务'
        for 任务 in 状态['tasks']:
            if 任务.是删除() or 任务.id==当前.id:
                continue
            if 当前.id in 任务.blockedBy:
                raise 团队状态不允许(f'团队任务 {当前.id!r} 仍阻塞着 {任务.id!r}')
        return 当前.改(status='deleted')

    def _依赖(自身,值列表,状态,自身标识=None):
        '对照当前任务图校验并去重依赖 id'
        见过的阻塞=set()
        结果=[]
        for 标识 in 值列表:
            标识=团队任务标识(标识)
            if 标识==自身标识:
                raise 团队参数非法('任务不能阻塞自己')
            if 标识 in 见过的阻塞:
                raise 团队参数非法(f'重复的阻塞 {标识!r}')
            任务=next((候选 for 候选 in 状态['tasks'] if 候选.id==标识),None)
            if 任务 is None or 任务.是删除():
                raise 团队目标不存在(f'阻塞任务 {标识!r} 不存在')
            见过的阻塞.add(标识)
            结果.append(标识)
        return 结果

    def _规范化写范围(自身,值列表):
        '规范化并去重任务写范围'
        return list(dict.fromkeys(写入范围(值) for 值 in 值列表))

    def _断言任务图(自身,状态,候选):
        '校验完整活动任务图；非法图直接以参数非法抛出'
        断言任务图候选(状态['tasks'],候选)


class 授权检查:
    '''一次任务变更的调用方身份。任务变更要么由 Lead 发起，要么由任务所有者发起'''

    def __init__(自身,调用方,领队,任务):
        '记下三方身份，算好两个谓词'
        自身.调用方=调用方
        自身.领队=领队
        自身.是领导=调用方.id==领队.id
        自身._是所有者=任务.ownerId==调用方.id

    def 断言所有者(自身):
        '任务变更需要其所有者或 Lead'
        if not 自身.是领导 and not 自身._是所有者:
            raise 团队身份不足('任务变更需要它的所有者或 Team Lead')
