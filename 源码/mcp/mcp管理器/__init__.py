'mcp 服务器管理器：按配置与插件登记两类来源维护一组 mcp 客户端实例，并提供状态、重启与探测'
import threading
from dataclasses import dataclass as 数据类
from ...依赖.cordis import 服务
from .异常 import mcp管理器错误
from .条目 import 规范化条目,校验条目表,服务器条目
from .实例 import 挂载实例

__all__=['包名','mcp管理器插件','mcp服务器管理器','mcp管理器错误']

包名='@deepseek-ai/dsh-mcp-manager'


@数据类(frozen=True)
class 清理失败:
    '卸实例时没能确认关掉。写给监听者时再组回原键'
    关闭已确认:bool
    清理错误:str

    def 成字典(自身):
        '状态事件里的原键'
        return {'closeConfirmed':自身.关闭已确认,'cleanupError':自身.清理错误}

@数据类(frozen=True)
class 服务器状态:
    '一台服务器的运行状态。离开本包时按当时的状态组回原键'
    状态:str
    尝试:object=None
    原因:object=None
    最近错误:object=None
    结果:object=None

    def 成字典(自身):
        '列表和状态事件里的原键。没出现过的字段不写'
        if 自身.状态=='connecting':
            return {'state':'connecting','attempt':自身.尝试}
        if 自身.状态=='disabled':
            return {'state':'disabled'}
        if 自身.状态=='connected':
            return {'state':'connected'}
        if 自身.原因=='load':
            return {'state':'failed','reason':'load','lastError':自身.最近错误}
        return {'state':'failed','reason':'cleanup','result':自身.结果.成字典()}

@数据类
class 实例记录:
    '一台服务器的运行时记账。条目快照与当前条目不等即需重建'
    条目快照:服务器条目
    实例:object=None
    授权:object=None
    已退役:bool=False
    失败:object=None


class mcp服务器管理器(服务):
    '重建与重启串行，探测独立进行'
    依赖=['tools']#子实例的工具都挂在管理器纤程下

    def __init__(自身,上下文,配置值=None):
        '校验条目后建服。子实例都挂在管理器纤程下，拆管理器就把它们一起拆'
        super().__init__(上下文,'mcpManager')
        自身._拥有者上下文=上下文
        自身._实例表={}#名 → 实例记录
        自身._状态表={}#名 → 状态
        自身._登记表={}#名 → 插件登记的条目
        自身._监听表=set()#watch 唤醒
        自身._已停止=False
        自身._锁=threading.RLock()#串行化重建与重启
        服务器表=(配置值['servers'] if 配置值 is not None and 'servers' in 配置值 else {})
        自身._配置服务器={名:规范化条目(名,条目) for 名,条目 in 服务器表.items()}
        校验条目表(自身._全部条目())
        def 登记关闭():
            '卸下时停掉全部实例'
            def 清理():
                '停止并逐台卸载'
                自身._停止()
            return 清理
        上下文.副作用(登记关闭,'mcp-manager: lifetime')
        def 装配置监听():
            '易失更新时对账'
            def 易失更新(*参数):
                '配置条目变了就重建'
                自身._对账('config reconcile')
            return 上下文.监听('loader/volatile-update',易失更新)
        上下文.副作用(装配置监听,'mcp-manager: volatile update')
        def 初始对账():
            '第一个对账等本纤程激活后再跑，避免与激活赛跑'
            自身._调度(自身._对账一次,'initial reconcile')
        if hasattr(上下文,'纤程') and 上下文.纤程 is not None:
            上下文.纤程.等待()
        初始对账()

    def list(自身):
        '读全部服务器的视图，不挂载也不探测'
        条目表=自身._全部条目()
        名字表=list(条目表)
        for 名 in 自身._实例表:
            if 名 not in 条目表:
                名字表.append(名)
        结果=[]
        for 名 in 名字表:
            记录=自身._实例表.get(名)
            视图={'name':名,'configured':名 in 条目表,'status':自身._当前状态(名,条目表).成字典()}
            if 记录 is not None and 记录.授权 is not None:
                视图['authorization']=记录.授权
            结果.append(视图)
        return 结果

    def 登记(自身,名,条目):
        '为一个插件的生命周期登记一台服务器，返回幂等拆除器'
        已规范化=规范化条目(名,dict(条目,enabled=True))
        状态={'有效':True}
        def 生效():
            '登记进表并在拆除时移除'
            if 自身._已停止:
                raise mcp管理器错误('mcp-manager：管理器已经停止')
            if 名 in 自身._配置服务器 or 名 in 自身._登记表:
                raise mcp管理器错误(f'mcp-manager：服务器「{名}」已经配置或登记')
            校验条目表({**自身._全部条目(),名:已规范化})
            自身._登记表[名]=已规范化
            自身._条目变化(f'registration of "{名}"')
            def 拆除():
                '移除登记并重建'
                自身._登记表.pop(名,None)
                if not 自身._已停止:
                    自身._条目变化(f'removal of "{名}"')
            return 拆除
        拆除=自身._拥有者上下文.副作用(生效,'mcpManager.register()')
        def 幂等拆除():
            '只拆一次'
            if not 状态['有效']:
                return
            状态['有效']=False
            拆除()
        return 幂等拆除

    def watch(自身):
        '读当前全部服务器视图。管理面板每次读都拿到完整一份'
        if 自身._已停止:
            raise mcp管理器错误('mcp-manager：管理器已经停止')
        return 自身.list()

    def 重启(自身,名):
        '按当前条目重建一台服务器'
        with 自身._锁:
            if 名 not in 自身._全部条目():
                raise mcp管理器错误(f'mcp-manager：未知服务器「{名}」')
            自身._重新挂载(名)

    def 开始授权(自身,名):
        '开始一次显式 OAuth 授权'
        记录=自身._要求记录(名)
        if 记录.授权 is None:
            raise mcp管理器错误('mcp-manager：这台服务器没有配置 OAuth')
        return 记录.授权['start']()

    def 取消授权(自身,名,标识):
        '取消一次授权尝试'
        记录=自身._实例表.get(名)
        if 记录 is not None and 记录.授权 is not None:
            记录.授权['cancel'](标识)

    def 注销(自身,名):
        '清掉本地授权并重建'
        with 自身._锁:
            记录=自身._要求记录(名)
            自身._卸载(名,记录)
            自身._重新挂载(名)

    def _要求记录(自身,名):
        '取运行记录，未知时抛错'
        if 自身._已停止:
            raise mcp管理器错误('mcp-manager：管理器已经停止')
        记录=自身._实例表.get(名)
        if 记录 is None:
            raise mcp管理器错误(f'mcp-manager：未知服务器「{名}」')
        return 记录

    def _全部条目(自身):
        '配置条目在前，插件登记条目在后'
        表=dict(自身._配置服务器)
        表.update(自身._登记表)
        return 表

    def _当前状态(自身,名,条目表=None):
        '取当前状态，没有就按是否启用给一个初值'
        if 名 in 自身._状态表:
            return 自身._状态表[名]
        表=自身._全部条目() if 条目表 is None else 条目表
        条目=表.get(名)
        if 条目 is not None and 条目.是否启用:
            return 服务器状态('connecting',尝试=0)
        return 服务器状态('disabled')

    def _条目变化(自身,原因):
        '条目变了：退役变了的记录，然后排队对账'
        条目表=自身._全部条目()
        for 名,记录 in list(自身._实例表.items()):
            if 记录.条目快照!=条目表.get(名):
                记录.已退役=True
        自身._唤醒()
        自身._调度(自身._对账一次,原因)

    def _调度(自身,操作,原因):
        '新线程里在锁下跑一次操作，失败只记日志'
        def 执行():
            '执行并按需记日志'
            with 自身._锁:
                if 自身._已停止:
                    return
                try:
                    操作()
                except BaseException as 错误:
                    自身._拥有者上下文.日志.错误(f'mcp-manager：{原因}失败，{错误}')
        threading.Thread(target=执行,daemon=True).start()

    def _对账(自身,原因):
        '条目变化后的对账入口'
        自身._调度(自身._对账一次,原因)

    def _对账一次(自身):
        '把运行实例集合与当前条目对齐'
        服务器表=自身._全部条目()
        for 名,记录 in list(自身._实例表.items()):
            条目=服务器表.get(名)
            if (not 记录.已退役) and 条目 is not None and 条目==记录.条目快照:
                continue
            自身._卸载(名,记录)
        for 名 in list(自身._状态表):
            if 名 not in 服务器表 and 名 not in 自身._实例表:
                del 自身._状态表[名]
        自身._唤醒()
        for 名,条目 in 服务器表.items():
            记录=自身._实例表.get(名)
            if 记录 is not None and (记录.已退役 or 记录.失败 is not None):
                continue
            if not 条目.是否启用:
                自身._设状态(名,服务器状态('disabled'))
                continue
            if 记录 is not None and 记录.实例 is not None:
                continue
            自身._挂载(名,条目,记录)

    def _重新挂载(自身,名):
        '卸下旧实例，再按当前条目挂一次'
        记录=自身._实例表.get(名)
        if 记录 is not None:
            自身._卸载(名,记录)
        条目=自身._全部条目().get(名)
        if 条目 is None or 自身._已停止:
            return
        if not 条目.是否启用:
            自身._设状态(名,服务器状态('disabled'))
            return
        自身._挂载(名,条目)

    def _挂载(自身,名,条目,已有=None):
        '按条目挂一台实例'
        if 自身._已停止 or 自身._全部条目().get(名)!=条目:
            return
        记录=已有 if 已有 is not None else 实例记录(条目)
        自身._实例表[名]=记录
        自身._设状态(名,服务器状态('connecting',尝试=0))
        实例=挂载实例(自身._拥有者上下文,名,条目)
        记录.实例=实例
        def 就绪后():
            '第一次尝试落定后发布状态'
            if 记录.已退役:
                return
            结果=实例.就绪()
            if 结果.错误 is not None:
                自身._设状态(名,服务器状态('failed',原因='load',最近错误=str(结果.错误)))
                return
            自身._设状态(名,服务器状态('connected'))
        threading.Thread(target=就绪后,daemon=True).start()

    def _卸载(自身,名,记录):
        '退役并关掉一台实例，成功才从表里删掉'
        记录.已退役=True
        关闭完成=True
        if 记录.实例 is not None:
            try:
                记录.实例.拆除()
            except BaseException as 错误:
                关闭完成=False
                记录.失败=清理失败(False,str(错误))
                自身._设状态(名,服务器状态('failed',原因='cleanup',结果=记录.失败))
        if 关闭完成:
            自身._实例表.pop(名,None)
        return 关闭完成

    def _设状态(自身,名,状态):
        '记下并广播状态变化'
        if 名 not in 自身._全部条目() and 名 not in 自身._实例表:
            return
        if 自身._状态表.get(名)==状态:
            return
        自身._状态表[名]=状态
        自身._唤醒()
        if 自身._已停止:
            return
        def 广播():
            '并行通知监听者，异常只记日志'
            try:
                自身._拥有者上下文.并行('mcp-manager/status',名,状态.成字典())
            except BaseException as 错误:
                自身._拥有者上下文.日志.错误(f'mcp-manager：「{名}」的状态监听者失败了，{错误}')
        threading.Thread(target=广播,daemon=True).start()

    def _唤醒(自身):
        '唤醒全部 watch 跟随者'
        for 唤醒 in list(自身._监听表):
            唤醒()

    def 关注(自身,唤醒):
        '新增一个 watch 跟随者，返回移除器'
        自身._监听表.add(唤醒)
        def 移除():
            '移除跟随者'
            自身._监听表.discard(唤醒)
        return 移除

    def _停止(自身):
        '停掉全部实例'
        自身._已停止=True
        for 名,记录 in list(自身._实例表.items()):
            自身._卸载(名,记录)


class mcp管理器插件:
    '挂上管理器服务'
    依赖=['tools']#子实例的工具都挂在管理器纤程下

    def __init__(自身,上下文,配置值=None):
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        mcp服务器管理器(自身.上下文,自身.配置值)

default=mcp管理器插件