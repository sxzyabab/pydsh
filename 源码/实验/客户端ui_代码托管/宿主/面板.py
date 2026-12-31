'一个被关注会话的面板状态。检查一次只跑一个，进行中再来的请求共用一次追加'
from __future__ import annotations
lazy import threading
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....工具.线程调度 import 线程调度器
lazy from ....内核.会话 import 插件记录工具
lazy from ....工具.超时 import 超时原因
lazy from ....沙盒.沙盒策略 import 政策解析请求
lazy from .git import 判断有分支,检查检出,创建目录内git
lazy from .本地差异 import 统计本地变更
lazy from .解析 import 拆分上游分支,排列远端顺序
lazy from .工作树 import 判断位于其下,工作树记录
lazy from ....文件系统.文件系统 import 解析选项
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.会话 import 会话,会话事件
    from .工作树 import 工作树创建

__all__=['会话面板','检查缺失工作树']

def 拼接宿主键(仓库:dict)->str:
    '家族和主机，用来判断登录探测是否还对应当前仓库'
    return 仓库['forge']+':'+仓库['host']


def 判断工作树相同(左侧:dict,右侧:dict)->bool:
    '工作树事实没变就不重复发布'
    左缺失=None if 左侧['missing'] is None else 左侧['missing'].get('branchExists')
    右缺失=None if 右侧['missing'] is None else 右侧['missing'].get('branchExists')
    return 左侧['editable']==右侧['editable'] and 左侧['blocker']==右侧['blocker'] and 左侧['request']==右侧['request'] and 左侧['created']==右侧['created'] and 左侧['creation']==右侧['creation'] and 左侧['failure']==右侧['failure'] and 左缺失==右缺失 and 左侧['restoration']==右侧['restoration'] and 左侧['waiting']==右侧['waiting']


def 检查缺失工作树(上下文:上下文,配置:dict,会话:会话,状态:dict,目录:str,信号:object)->dict|None:
    '会话正在用的工作树目录不在了，就返回它。目录还在且检出对得上则 None'
    创建记录=状态['created']
    if 创建记录 is None or not 判断位于其下(创建记录['path'],目录):
        return None
    if not 状态['restoring'] and 上下文.fs.链接状态(创建记录['path'],None) is not None:
        git=创建目录内git(上下文,配置,会话,创建记录['path'],None)
        顶层结果=git('rev-parse',['rev-parse','--show-toplevel'],(0,128))
        if 顶层结果['exitCode']==0:
            目标=上下文.fs.解析(创建记录['path'])
            检出根=上下文.fs.解析(顶层结果['stdout'].replace('\r\n','').replace('\n',''),解析选项(创建记录['path']))
            if 检出根.目标键==目标.目标键:
                公共=git('common-dir',['rev-parse','--path-format=absolute','--git-common-dir'])
                源输出=创建目录内git(上下文,配置,会话,创建记录['repositoryRoot'],None)(
                    'common-dir',['rev-parse','--path-format=absolute','--git-common-dir'],
                )
                实际=上下文.fs.解析(公共['stdout'].replace('\r\n','').replace('\n',''),解析选项(创建记录['path']))
                期望=上下文.fs.解析(源输出['stdout'].replace('\r\n','').replace('\n',''),解析选项(创建记录['repositoryRoot']))
                if 实际.目标键==期望.目标键:
                    return None
    try:
        return {'branchExists':判断有分支(上下文,配置,会话,创建记录['repositoryRoot'],创建记录['branch'],None)}
    except BaseException as 错误:
        if not 状态['restoring']:
            raise 错误
        return {'branchExists':None}


class 会话面板:
    '一个会话的面板。最后一个关注方离开时由调用方拆掉'
    def __init__(自身,上下文:上下文,配置:dict,会话:会话,创建器:工作树创建,空闲:可调用):
        '从当前目录和绑定开始，并启动第一次检查'
        自身.上下文=上下文
        自身.配置=配置
        自身.会话=会话
        自身.创建器=创建器
        自身.空闲=空闲
        自身.关注=set()
        自身.条件=threading.Condition()
        自身.互斥锁=threading.Lock()
        自身.任务=set()
        自身.快照表={}
        自身.阻挡=None
        自身.缺失=None
        自身.当前检查=None
        自身.再跑=None
        自身.发现键=None
        自身.当前={
            'directory':上下文.workingDirectory.取当前目录(会话),
            'checkout':{'state':'pending'},
            'repository':None,
            'readiness':None,
            'changeRequests':自身._条目(上下文.forgeSession.变更请求(会话)),
            'worktree':自身._工作树(),
            'local':None,
        }
        自身.停止监视=上下文.forgeSession.监视(会话,自身._绑定变了)
        自身.检查()

    def 跟随(自身,信号:object):
        '先交出当前状态，再交出之后的状态。调用方关掉生成器时结束'
        def 通知():
            '叫醒这个关注方'
            with 自身.条件:
                自身.条件.notify_all()
        自身.关注.add(通知)
        try:
            交出快照=None
            while True:
                with 自身.条件:
                    if 自身.当前 is 交出快照:
                        自身.条件.wait(0.05)
                        continue
                    交出快照=自身.当前
                    快照=交出快照
                yield 快照
        finally:
            自身.关注.discard(通知)
            if len(自身.关注)==0:
                自身.空闲()

    def 观察(自身,事件:会话事件):
        '目录变化、工具结果和沙箱模式重新检查。轮次、步骤和工作树记录更新工作树事实'
        种类=事件.类型
        if 种类=='working-directory/change':
            自身.发布({
                **自身.当前,
                'directory':事件.数据['cwd'],
                'checkout':{'state':'pending'},
                'local':None,
            })
            自身.检查()
        elif 种类 in ('tool/result','sandbox/mode'):
            自身.检查()
        elif 种类 in ('turn/start','step/start') or (插件记录工具.解析插件记录(事件) or {}).get('type')==工作树记录:
            自身.更新工作树()

    def 更新工作树(自身):
        '工作树事实变了才发布'
        工作树=自身._工作树()
        if not 判断工作树相同(工作树,自身.当前['worktree']):
            自身.发布({**自身.当前,'worktree':工作树})

    def 标记恢复完成(自身):
        '重新检出之后先忘掉缺失。下一次发布会带上，检查再确认'
        自身.缺失=None

    def 重新检查(自身):
        '目录又出现之后再检查一次'
        自身.检查()

    def 检查缺失(自身,信号:object)->dict|None:
        '再确认所在工作树是否还在，并把变化发布出去'
        目录=自身.当前['directory']
        状态=自身.上下文.sessionProjections.状态(自身.会话,'forgeWorktree')
        缺失=检查缺失工作树(自身.上下文,自身.配置,自身.会话,状态,目录,信号)
        if 自身.当前['directory']==目录:
            自身.缺失=缺失
            自身.更新工作树()
        return 缺失

    def 刷新(自身):
        '重新检查检出和登录，并让每个绑定立刻再轮询。检查和探测结束后返回'
        自身.发现键=None
        检查门=自身.检查()
        探测门=None
        if 自身.当前['repository'] is not None:
            探测门=自身._探测(自身.当前['repository'])
        for 条目 in 自身.当前['changeRequests']:
            if 条目.get('ref') is not None:
                自身.上下文.forge.刷新(条目['ref'])
        检查门.wait()
        if 探测门 is not None:
            探测门.wait()

    def 拆除(自身):
        '停绑定监视，并等到进行中的检查和探测结束'
        if callable(自身.停止监视):
            自身.停止监视()
        with 自身.条件:
            自身.条件.notify_all()
        with 自身.互斥锁:
            门表=list(自身.任务)
        for 完成门 in 门表:
            完成门.wait()

    def _绑定变了(自身,变更请求:list):
        '绑定列表变了就换面板里的条目，并保留已有快照'
        自身.发布({**自身.当前,'changeRequests':自身._条目(变更请求)})

    def _条目(自身,变更请求:list)->list:
        '成功的轮询快照留下来。后来的失败不把标题冲掉'
        结果=[]
        for 条目 in 变更请求:
            更新=条目.get('update')
            if isinstance(更新,dict) and 'snapshot' in 更新:
                自身.快照表[条目['url']]=更新['snapshot']
            副本=dict(条目)
            副本['snapshot']=自身.快照表.get(条目['url'])
            结果.append(副本)
        return 结果

    def _工作树(自身)->dict:
        '投影、正在进行的创建和恢复，以及最后一次失败'
        状态=自身.上下文.sessionProjections.状态(自身.会话,'forgeWorktree')
        return {
            'editable':自身.上下文.get('worktrees') is not None and not 状态['locked'] and 状态['created'] is None,
            'blocker':自身.阻挡,
            'request':状态['request'],
            'created':状态['created'],
            'creation':自身.创建器.读取进行中(自身.会话),
            'failure':自身.创建器.读取创建失败(自身.会话),
            'missing':自身.缺失,
            'restoration':自身.创建器.读取恢复进度(自身.会话),
            'waiting':自身.创建器.读取等待种类(自身.会话),
        }

    def 发布(自身,下一:dict):
        '换上新状态并叫醒关注方'
        with 自身.条件:
            自身.当前=下一
            自身.条件.notify_all()
        for 通知 in list(自身.关注):
            通知()

    def _跑(自身,函数:可调用)->object:
        '在线程里跑。拆除会等到它结束'
        完成门=threading.Event()
        with 自身.互斥锁:
            自身.任务.add(完成门)

        def 包住执行():
            '跑完就从待等集合里拿走'
            try:
                函数()
            finally:
                完成门.set()
                with 自身.互斥锁:
                    自身.任务.discard(完成门)

        threading.Thread(target=包住执行, daemon=True).start()
        return 完成门

    def 检查(自身)->object:
        '一次只检查一个。进行中再来的请求共用一次追加，并等到那次结束'
        盒子={'门':threading.Event()}
        with 自身.互斥锁:
            if 自身.当前检查 is None:
                自身.当前检查=盒子
                自身._跑(lambda:自身._跑检查(盒子))
            elif 自身.再跑 is None:
                自身.再跑=盒子
            else:
                return 自身.再跑['门']
        return 盒子['门']

    def _跑检查(自身,盒子:dict):
        '跑完这一次。还有追加就接着跑追加'
        try:
            自身._检查一次()
        finally:
            with 自身.互斥锁:
                再跑=自身.再跑
                自身.再跑=None
                if 再跑 is None:
                    自身.当前检查=None
                else:
                    自身.当前检查=再跑
            盒子['门'].set()
            if 再跑 is not None:
                自身._跑检查(再跑)

    def _检查一次(自身):
        '检查当前目录。会话已经离开这个目录就丢掉结果'
        目录=自身.当前['directory']
        检出={'state':'failed','message':''}
        仓库=None
        阻挡=None
        本地=None
        上游=None
        #一次算出检出、仓库和本地变更；抛错就记成 failed
        try:
            检查=检查检出(自身.上下文,自身.配置,自身.会话,目录,None)
            if 检查 is None:
                检出={'state':'none'}
                阻挡='not-git'
            else:
                检出={'state':'ready','checkout':检查['checkout']}
                仓库=自身._认出(检查)
                上游=自身._上游(检查)
                阻挡=自身._阻挡(检查)
                本地=自身._本地(检查)
        except BaseException as 错误:
            检出={'state':'failed','message':str(错误)}
        #缺失查失败不挡住发布
        缺失=None
        try:
            状态=自身.上下文.sessionProjections.状态(自身.会话,'forgeWorktree')
            缺失=检查缺失工作树(自身.上下文,自身.配置,自身.会话,状态,目录,None)
        except BaseException:
            缺失=None
        if 自身.当前['directory']!=目录:
            return
        #目录仍是这一次的才发布，换了主机再探测登录
        自身.阻挡=阻挡
        自身.缺失=缺失
        同一宿主=仓库 is not None and 自身.当前['repository'] is not None and 拼接宿主键(仓库)==拼接宿主键(自身.当前['repository'])
        就绪=自身.当前['readiness'] if 同一宿主 else None
        自身.发布({
            **自身.当前,
            'checkout':检出,
            'repository':仓库,
            'readiness':就绪,
            'worktree':自身._工作树(),
            'local':本地,
        })
        if 仓库 is not None and not 同一宿主:
            自身._探测(仓库)
        if 上游 is not None:
            自身._发现(上游)

    def _上游(自身,检查:dict)->dict|None:
        '上游分支，以及提供方认得出的第一个远端网址'
        跟踪=拆分上游分支(检查['upstream'],检查['remotes'])
        if 跟踪 is None:
            return None
        for 网址 in 跟踪['remote']['urls']:
            if 自身.上下文.forge.从远端找仓库(网址) is not None:
                return {'remote':网址,'branch':跟踪['branch']}
        return None

    def _发现(自身,上游:dict):
        '同一远端和分支在刷新前只查找一次'
        发现标记=上游['remote']+'\n'+上游['branch']
        if 自身.发现键==发现标记:
            return
        自身.发现键=发现标记

        def 查找分支():
            '查找并记下打开的变更请求。失败只记日志'
            try:
                自身.上下文.forgeSession.发现分支(自身.会话,上游['remote'],上游['branch'])
            except Exception as 错误:
                自身.上下文.logger.warn('forge-panel：发现分支失败：'+str(错误))

        自身._跑(查找分支)

    def _阻挡(自身,检查:dict)->str|None:
        '沙箱写不了检出或公共 Git 目录时，不能新建工作树'
        政策=自身.上下文.sandboxPolicy.解析(政策解析请求(自身.会话))
        if 政策.模式=='danger-full-access':
            return None
        if 政策.模式=='read-only':
            return 'read-only'
        工作区根=自身.上下文.fs.进程路径(自身.上下文.fs.解析(政策.工作区根))
        if 判断位于其下(工作区根,检查['checkout']['root']) and 判断位于其下(工作区根,检查['commonDir']):
            return None
        return 'outside-writable-root'

    def _本地(自身,检查:dict)->dict|None:
        '统计分支范围。失败只把本地变更卡片藏起来'
        try:
            return 统计本地变更(自身.上下文,自身.配置,自身.会话,检查,自身._工作树()['created'],None)
        except BaseException:
            return None

    def _认出(自身,检查:dict)->dict|None:
        '按远端顺序，第一个认得出的网址就是这个检出的仓库'
        for 远端 in 排列远端顺序(检查['upstream'],检查['remotes']):
            for 网址 in 远端['urls']:
                仓库=自身.上下文.forge.从远端找仓库(网址)
                if 仓库 is not None:
                    return 仓库
        return None

    def _探测(自身,仓库:dict)->object:
        '在时限内问这个主机能不能登录。面板已经换了主机就丢掉结果'
        主机=拼接宿主键(仓库)

        def 探测就绪():
            '探测结束才返回。失败记成不可用'
            截止=threading.Event()
            截止原因=None
            def 到点():
                '到点记下超时异常并置位'
                nonlocal 截止原因#改截止原因
                if not 截止.is_set():
                    截止原因=超时原因('FORGE_PANEL_READINESS_TIMEOUT',自身.配置['readinessTimeoutMs'])
                截止.set()
            定时=线程调度器.排期(自身.配置['readinessTimeoutMs'],到点)
            try:
                try:
                    就绪=自身.上下文.forge.就绪(仓库,None)
                    if isinstance(截止原因,BaseException) and 截止.is_set():
                        raise 截止原因
                except BaseException as 错误:
                    就绪={'state':'unavailable','message':str(错误)}
                if 自身.当前['repository'] is None or 拼接宿主键(自身.当前['repository'])!=主机:
                    return
                自身.发布({**自身.当前,'readiness':就绪})
            finally:
                定时()

        return 自身._跑(探测就绪)
