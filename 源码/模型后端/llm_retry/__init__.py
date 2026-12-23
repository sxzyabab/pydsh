'按提供方政策恢复失败的模型请求。每次等待前先把重试写进会话，投影键记下已经重试的次数。'
from __future__ import annotations
from collections.abc import Callable as 可调用
import random,threading,time,uuid
from dataclasses import dataclass as 数据类
from typing import TYPE_CHECKING as 仅类型检查
from ...基础设施.通用工具 import 紧凑json编码,是否正有限数
from ..llm import 始终重试政策,普通重试政策
from . import (
    标识构造,
    异常,
)
from .标识构造 import 重试身份
from .异常 import 重试错误
from ...会话.会话投影 import 投影定义
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=(
    '配置',
    'llm_retry插件',
    '重试身份','重试错误',
)

配置={}#本插件不收配置；政策写在各提供方配置里

################################ 下游结局 ################################

@数据类(frozen=True)
class 下游决策:
    '下游恢复交回的决策。决策为 None 表示下游不恢复'
    决策:object

    def 是否要求重试(自身)->bool:
        '下游明确要求循环重试时为真。空值与其他动作都算不恢复'
        return isinstance(自身.决策,dict) and 自身.决策.get('kind')=='retry'

@数据类(frozen=True)
class 下游错误:
    '下游恢复抛出的错误。始终政策忽略它，按自己的退避继续'
    错误:Exception

################################ 投影单元 ################################

class 重试投影:
    '''llmRetry 单元：按提供方与政策指纹记下这条重试链已经重试了几次。

    检查点状态是会话落盘记录，键由提供方与政策指纹拼成紧凑 JSON，值只有次数与链身份，
    因此保持线协议键的 dict。'''
    键='llmRetry'
    版本=1

    @classmethod
    def 定义(类)->投影定义:
        '交给会话投影注册表的单元定义'
        return 投影定义(类.键,类.版本,类.校验状态,类.初态,类.应用)

    @staticmethod
    def 初态()->dict:
        '每个会话从空表开始。注册表按形参个数调用，这里不收会话头'
        return {}

    @staticmethod
    def 应用(状态:dict,事件:object)->dict:
        '新步或回合结束清空。同一次重试不重复记'
        类型=事件.类型
        if 类型=='step/start' or 类型=='turn/end':
            return {}
        if 类型!='llm/retry':
            return 状态
        数据=事件.数据
        状态键=重试投影.状态键(数据['provider'],数据['policyKey'])
        记下的=状态[状态键] if 状态键 in 状态 else None
        #同一条链的同一序号重复落盘时原样交回，引用不变才不会触发重复发布
        if (记下的 is not None
                and 记下的['retry']==数据['retry']
                and 记下的['retryId']==数据['retryId']):
            return 状态
        下一=dict(状态)
        下一[状态键]={'retry':数据['retry'],'retryId':数据['retryId']}
        return 下一

    @staticmethod
    def 校验状态(状态:object)->dict:
        '每一项都是非负次数加字符串身份。畸形行按 TypeError 或 ValueError 拒绝'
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

    @staticmethod
    def 政策指纹(政策:普通重试政策|始终重试政策)->str:
        '同一政策得到同一串。始终模式不含次数和错误码'
        if isinstance(政策,始终重试政策):
            return 紧凑json编码([
                'always',政策.初始延迟毫秒,政策.最大延迟毫秒,政策.抖动比例,
            ])
        可重试码=sorted(政策.可重试码)
        return 紧凑json编码([
            'normal',政策.最大重试次数,可重试码,
            政策.初始延迟毫秒,政策.最大延迟毫秒,政策.抖动比例,
        ])

    @staticmethod
    def 状态键(提供方:str,政策键:str)->str:
        '投影表的键。提供方和政策指纹绑在一起'
        return 紧凑json编码([提供方,政策键])

################################ 活动恢复 ################################

class 活动恢复表:
    '记下还在跑的恢复，拆除时等它们自己结束'
    def __init__(自身):
        '空表；排空事件已置位，表示没有在跑的恢复'
        自身.锁=threading.Lock()
        自身.进行中计数=0
        自身.排空事件=threading.Event()
        自身.排空事件.set()
        自身.占用线程=set()

    def 执行(自身,恢复:请求恢复,载荷:dict,下一步:可调用)->object:
        '跑一次恢复，期间算作活动；结束后减一，归零即置位排空'
        线程号=threading.get_ident()
        with 自身.锁:
            自身.进行中计数+=1
            自身.占用线程.add(线程号)
            自身.排空事件.clear()
        try:
            return 恢复.处理(载荷,下一步)
        finally:
            with 自身.锁:
                自身.占用线程.discard(线程号)
                自身.进行中计数-=1
                if 自身.进行中计数==0:
                    自身.排空事件.set()

    def 等待排空(自身):
        '等其它线程上的恢复结束。本线程正在恢复时不能等自己，否则自等自己'
        with 自身.锁:
            本线程在内=threading.get_ident() in 自身.占用线程
        if not 本线程在内:
            自身.排空事件.wait()

################################ 恢复 ################################

class 请求恢复:
    '一次请求错误的恢复：先问下游，再看次数与等待，最后落日志等一次'
    def __init__(自身,上下文:上下文):
        '收下上下文；投影与活动恢复表由插件在初始化时接线'
        自身.上下文=上下文

    def 处理(自身,载荷:dict,下一步:可调用)->object:
        '''交回 {"kind":"retry"} 让循环重试；交回下一步() 的决策表示委托下游；
        交回 None 表示本插件不恢复，循环按这次失败收场'''
        政策=载荷['retryPolicy'] if 'retryPolicy' in 载荷 else None
        if 政策 is None:
            return 下一步()
        if 自身.上下文.纤程.编号 is None:
            return None
        提供方=载荷['provider']
        失败=载荷['failure']
        #始终政策先问下游；下游已经要重试就直接返回，抛错则按自己的退避继续
        if isinstance(政策,始终重试政策):
            下游=请求恢复.接住下游(下一步)
            if isinstance(下游,下游错误):
                自身.上下文.日志.警告(
                    f'llm-retry: 提供方 "{提供方}" 的始终政策忽略了下游恢复失败：'
                    +type(下游.错误).__name__,
                )
            elif 下游.是否要求重试():
                return 下游.决策
        elif not 政策.可重试(失败['code']):
            return 下一步()

        #同一提供方和政策指纹下，次数达到上限就不再重试
        政策键=重试投影.政策指纹(政策)
        状态键=重试投影.状态键(提供方,政策键)
        重试状态=自身.上下文.sessionProjections.状态(载荷['agent'].session,重试投影.键)
        if 重试状态 is None:
            重试状态={}
        先前=重试状态[状态键] if 状态键 in 重试状态 else None
        上次序号=0 if 先前 is None else 先前['retry']
        if isinstance(政策,普通重试政策) and 上次序号>=政策.最大重试次数:
            return 下一步()
        重试序号=上次序号+1
        #这条链第一次签发身份，之后沿用投影里的 retryId
        链身份=重试身份(str(uuid.uuid4())) if 先前 is None else 先前['retryId']
        延迟毫秒=请求恢复.选择等待毫秒(政策,失败,重试序号)
        if 延迟毫秒 is None:
            return 下一步()
        return 请求恢复.记录并等待重试(载荷,政策,政策键,重试序号,链身份,延迟毫秒)

    @staticmethod
    def 接住下游(下一步:可调用)->下游决策|下游错误:
        '下游抛错也收成结局，避免打断始终重试'
        try:
            return 下游决策(下一步())
        except Exception as 错误:
            return 下游错误(错误)

    @staticmethod
    def 选择等待毫秒(政策:普通重试政策|始终重试政策,失败:dict,重试序号:int)->int|float|None:
        '提供方建议可用且不超上限就采用，否则按本地退避算；普通政策下建议超上限即放弃，交回 None'
        建议等待=None
        if 'providerRetryAfterMs' in 失败:
            建议等待=失败['providerRetryAfterMs']
        if not 是否正有限数(建议等待):
            return 请求恢复.计算本地延迟(政策,重试序号)
        if 建议等待<=政策.最大延迟毫秒:
            return 建议等待
        if isinstance(政策,普通重试政策):
            return None
        return 请求恢复.计算本地延迟(政策,重试序号)

    @staticmethod
    def 计算本地延迟(政策:普通重试政策|始终重试政策,重试序号:int)->float:
        '指数退避，封顶后再做对称抖动。抖动落在 1 加减抖动比例 的对称区间'
        指数=min(重试序号-1,1024)
        指数退避=min(政策.初始延迟毫秒*(2**指数),政策.最大延迟毫秒)
        抖动=1-政策.抖动比例+2*政策.抖动比例*random.random()
        return min(指数退避*抖动,政策.最大延迟毫秒)

    @staticmethod
    def 记录并等待重试(载荷:dict,政策:普通重试政策|始终重试政策,政策键:str,重试序号:int,链身份:str,延迟毫秒:int|float)->dict:
        '先落日志再等待，等完再记 retry-started。两份载荷都是落盘记录，键序与上游一致'
        轮次号=载荷['turn']
        步骤号=载荷['step']
        提供方=载荷['provider']
        失败=载荷['failure']
        #普通模式多带 maxRetries；始终模式不写，读方据此分辨
        if isinstance(政策,普通重试政策):
            事件数据={
                'retryId':链身份,
                'turn':轮次号,
                'step':步骤号,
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
                'turn':轮次号,
                'step':步骤号,
                'provider':提供方,
                'mode':'always',
                'policyKey':政策键,
                'retry':重试序号,
                'delayMs':延迟毫秒,
                'failure':失败,
            }
        会话=载荷['agent'].session
        会话.追加('llm/retry',事件数据)
        time.sleep(延迟毫秒/1000.0)
        会话.追加('llm/retry-started',{
            'retryId':链身份,'turn':轮次号,'step':步骤号,'retry':重试序号,
        })
        return {'kind':'retry'}

################################ 插件 ################################

class llm_retry插件:
    '挂上请求错误恢复。次数记在 llmRetry 投影里，不倒查日志'
    依赖=['agents','sessionProjections']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '构造时只暂存上下文和配置，投影留到初始化再登记'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '拒绝插件自己的政策，登记投影，再装上监听与拆除寿命'
        上下文=自身.上下文
        配置值={} if 自身.配置值 is None else 自身.配置值
        #本插件不接收政策；出现任何键都说明写错了位置
        if len(配置值)>0:
            键名=next(iter(配置值))
            if 键名=='retryPolicy':
                raise 重试错误('llm-retry: retryPolicy 应写在各提供方配置下')
            raise 重试错误(f'llm-retry: 未知键 "{键名}"')
        上下文.sessionProjections.登记(重试投影.定义())
        活动恢复=活动恢复表()
        恢复=请求恢复(上下文)

        def 监听请求错误(派发对象:object,载荷:dict,下一步:可调用)->object:
            '跑这一次恢复，并记入还在跑的集合'
            return 活动恢复.执行(恢复,载荷,下一步)

        #请求错误从这里进恢复
        去掉监听=上下文.监听('agent/request-error',监听请求错误)

        def 拆除重试监听():
            '摘监听后等排空。本线程正在恢复时不等自己；交回 None，不抛错'
            去掉监听()
            活动恢复.等待排空()
        上下文.副作用(拆除重试监听,'llm-retry: 中止并排空活动中的恢复')

default=llm_retry插件
