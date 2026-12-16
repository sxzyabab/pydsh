'按提供方政策恢复失败的模型请求。每次等待前先把重试写进会话，投影键记下已经重试的次数。'
import math,random,threading,time,uuid
from dataclasses import dataclass
from ...基础设施.通用工具 import 紧凑json编码
from ..llm import 始终重试政策,普通重试政策
from .标识构造 import 重试身份
from .异常 import 重试错误

配置={}

__all__=('配置','llm_retry插件','重试身份','重试错误')

@dataclass
class 下游结果:
    '下游恢复要么给出决策，要么抛了错。错误不是 None 时表示下游抛错'
    决策:object=None
    错误:object=None

def 校验配置(配置值):
    '本插件不接收政策。政策写在各提供方配置里'
    if len(配置值)==0:
        return
    键名=next(iter(配置值))
    if 键名=='retryPolicy':
        raise 重试错误('llm-retry: retryPolicy 应写在各提供方配置下')
    raise 重试错误(f'llm-retry: 未知键 "{键名}"')

def 接住下游(下一步):
    '下游抛错也收成结果，避免打断始终重试'
    try:
        return 下游结果(决策=下一步())
    except Exception as 错误:
        return 下游结果(错误=错误)

def 计算本地延迟(政策,重试序号,随机源):
    '指数退避，封顶后再做对称抖动'
    指数=min(重试序号-1,1024)
    指数退避=min(政策.初始延迟毫秒*(2**指数),政策.最大延迟毫秒)
    抖动=1-政策.抖动比例+2*政策.抖动比例*随机源()
    return min(指数退避*抖动,政策.最大延迟毫秒)

def 计算政策指纹(政策):
    '同一政策得到同一串。始终模式不含次数和错误码'
    if isinstance(政策,始终重试政策):
        return 紧凑json编码(['always',政策.初始延迟毫秒,政策.最大延迟毫秒,政策.抖动比例])
    可重试码=sorted(政策.可重试码)
    return 紧凑json编码([
        'normal',政策.最大重试次数,可重试码,
        政策.初始延迟毫秒,政策.最大延迟毫秒,政策.抖动比例,
    ])

def 计算重试状态键(提供方,政策键):
    '投影表的键。提供方和政策指纹绑在一起'
    return 紧凑json编码([提供方,政策键])

def 创建初始重试状态(会话头):
    '每个会话从空表开始'
    return {}

def 校验重试状态(状态):
    '每一项都是非负次数加字符串身份'
    if not isinstance(状态,dict):
        raise TypeError('重试状态必须是对象')
    for 状态键,状态项 in 状态.items():
        if not isinstance(状态键,str) or not isinstance(状态项,dict):
            raise TypeError('重试状态项必须是对象')
        次数=状态项['retry']
        if isinstance(次数,bool) or not isinstance(次数,int) or 次数<0:
            raise ValueError('retry 必须是非负整数')
        if not isinstance(状态项['retryId'],str):
            raise TypeError('retryId 必须是字符串')
    return 状态

def 折叠重试(状态,事件):
    '新步或回合结束清空。同一次重试不重复记'
    类型=事件['type']
    if 类型=='step/start' or 类型=='turn/end':
        return {}
    if 类型!='llm/retry':
        return 状态
    数据=事件['data']
    状态键=计算重试状态键(数据['provider'],数据['policyKey'])
    记下的重试=状态[状态键] if 状态键 in 状态 else None
    if 记下的重试 is not None and 记下的重试['retry']==数据['retry'] and 记下的重试['retryId']==数据['retryId']:
        return 状态
    下一=dict(状态)
    下一[状态键]={'retry':数据['retry'],'retryId':数据['retryId']}
    return 下一

class llm_retry插件:
    '挂上请求错误恢复。次数记在 llmRetry 投影里，不倒查日志'
    依赖=['agents','sessionProjections']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '构造时只暂存上下文和配置，投影留到初始化再登记'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        #启动时拒绝插件自己的政策，重试次数登记到 llmRetry 投影
        上下文=自身.上下文
        配置值=自身.配置值
        内部={}
        if 配置值 is None:
            配置值={}
        校验配置(配置值)
        上下文.sessionProjections.登记({
            'key':'llmRetry',
            'stateVersion':1,
            'stateSchema':校验重试状态,
            'init':创建初始重试状态,
            'apply':折叠重试,
        })
        #每次恢复加一，全部结束时排空事件才放行拆除
        随机源=内部['random'] if 'random' in 内部 else random.random
        进行中锁=threading.Lock()
        进行中=0
        排空=threading.Event()
        排空.set()
        占用线程=set()

        def 跟踪恢复(操作):
            '记下还在跑的恢复，拆除时等它们结束'
            nonlocal 进行中
            线程号=threading.get_ident()
            with 进行中锁:
                进行中+=1
                占用线程.add(线程号)
                排空.clear()
            try:
                return 操作()
            finally:
                with 进行中锁:
                    占用线程.discard(线程号)
                    进行中-=1
                    if 进行中==0:
                        排空.set()

        def 记录并等待重试(智能体,回合,步,失败,提供方,政策,政策键,重试序号,链身份,延迟毫秒):
            '先落日志再等待，等完再记 retry-started'
            #普通政策写入次数上限，始终政策的事件不带 maxRetries
            if isinstance(政策,普通重试政策):
                事件数据={
                    'retryId':链身份,
                    'turn':回合,
                    'step':步,
                    'provider':提供方,
                    'mode':'normal',
                    'policyKey':政策键,
                    'retry':重试序号,
                    'maxRetries':政策.最大重试次数,
                    'delayMs':延迟毫秒,
                    'failure':失败,
                }
            else:
                事件数据={
                    'retryId':链身份,
                    'turn':回合,
                    'step':步,
                    'provider':提供方,
                    'mode':'always',
                    'policyKey':政策键,
                    'retry':重试序号,
                    'delayMs':延迟毫秒,
                    'failure':失败,
                }

            智能体.session.追加('llm/retry',事件数据)
            time.sleep(延迟毫秒/1000.0)
            智能体.session.追加('llm/retry-started',{
                'retryId':链身份,'turn':回合,'step':步,'retry':重试序号,
            })
            return {'kind':'retry'}

        def 恢复请求(载荷,下一步):
            '没有政策或次数用尽时交给下游'
            政策=载荷['retryPolicy'] if 'retryPolicy' in 载荷 else None
            if 政策 is None:
                return 下一步()
            if 上下文.纤程.编号 is None:
                return None
            提供方=载荷['provider']
            #始终政策先收下游决策。下游已经要重试就直接返回
            if isinstance(政策,始终重试政策):
                下游=接住下游(下一步)
                if 下游.错误 is not None:
                    上下文.日志.警告(
                        f'llm-retry: 提供方 "{提供方}" 的始终政策忽略了下游恢复失败：'
                        +type(下游.错误).__name__,
                    )
                if 下游.错误 is None and isinstance(下游.决策,dict) and 下游.决策.get('kind')=='retry':
                    return 下游.决策
            elif 载荷['failure']['code'] not in 政策.可重试码:
                return 下一步()

            #同一提供方和政策指纹下，次数达到上限就不再重试
            政策键=计算政策指纹(政策)
            重试状态=上下文.sessionProjections.状态(载荷['agent'].session,'llmRetry')
            if 重试状态 is None:
                重试状态={}
            状态键=计算重试状态键(提供方,政策键)
            先前=重试状态[状态键] if 状态键 in 重试状态 else None
            上次序号=0 if 先前 is None else 先前['retry']
            if isinstance(政策,普通重试政策) and 上次序号>=政策.最大重试次数:
                return 下一步()
            重试序号=上次序号+1
            #这条链第一次签发身份，之后沿用投影里的 retryId
            if 先前 is None:
                链身份=重试身份(str(uuid.uuid4()))
            else:
                链身份=先前['retryId']

            #提供方等待可用且不超上限就采用，否则按本地退避算
            失败=载荷['failure']
            建议等待=失败['providerRetryAfterMs'] if 'providerRetryAfterMs' in 失败 else None
            建议有效=(
                建议等待 is not None
                and not isinstance(建议等待,bool)
                and isinstance(建议等待,(int,float))
                and math.isfinite(建议等待)
                and 建议等待>0
            )
            if 建议有效:
                if 建议等待>政策.最大延迟毫秒:
                    if isinstance(政策,普通重试政策):
                        return 下一步()
                    延迟毫秒=计算本地延迟(政策,重试序号,随机源)
                else:
                    延迟毫秒=建议等待
            else:
                延迟毫秒=计算本地延迟(政策,重试序号,随机源)
            return 记录并等待重试(
                载荷['agent'],载荷['turn'],载荷['step'],失败,提供方,政策,
                政策键,重试序号,链身份,延迟毫秒,
            )

        def 监听请求错误(派发对象,载荷,下一步):
            '跑这一次恢复，并记入还在跑的集合'
            def 执行本次恢复():
                '包成无参调用，让跟踪恢复包住这一次'
                return 恢复请求(载荷,下一步)
            return 跟踪恢复(执行本次恢复)

        #请求错误从这里进恢复
        去掉监听=上下文.监听('agent/request-error',监听请求错误)

        def 安装重试寿命():
            '拆掉监听，并等到还在跑的恢复自己结束'
            def 拆除重试监听():
                '等其它线程上的恢复结束。本线程正在恢复时不能再等自己'
                去掉监听()
                with 进行中锁:
                    本线程在内=threading.get_ident() in 占用线程
                if not 本线程在内:
                    排空.wait()
            return 拆除重试监听
        上下文.副作用(安装重试寿命,'llm-retry: 中止并排空活动中的恢复')

default=llm_retry插件
