from dataclasses import dataclass as 数据类
from ..支撑.轨迹记录 import 轨迹记录身份#稳定身份
from ....工具.线程调度 import 排期#搜索节流走进程内定时堆
from .视图投影 import 加用量,请求用量#用量累计

@数据类(frozen=True)
class 请求位:
    '按序号排的请求和对应助手节点'
    序号:object
    请求:object
    节点:object

__all__=['历史页节点数','搜索节流毫秒','实际时长存储','轨迹视图辅助']

历史页节点数=50
搜索节流毫秒=3000


class 实际时长存储:
    '轨迹按实测时长还是等宽绘制。这个开关只属于本页，写入即广播'
    def __init__(自身,上下文):
        '记下广播用的上下文，开关先关着'
        自身.上下文=上下文
        自身.值=False

    def 读快照(自身):
        '当前开关。两次变化之间是同一个布尔'
        return 自身.值

    def 设(自身,新取值):
        '写入开关并广播'
        自身.值=新取值 is True
        自身.上下文.广播('trajectory/duration-changed')


class 轨迹视图辅助:
    '历史分页、搜索索引节流与请求编号'
    def _尾下标(自身,节点列表):
        '历史尾序号在当前节点里的位置'
        return 自身._末个不大于(节点列表,自身.历史尾序号)

    def _末个不大于(自身,节点列表,序号):
        '最后一个 seq 不大于序号的下标'
        下标=-1
        for 位,节点 in enumerate(节点列表):
            if isinstance(节点,dict) and 节点.get('seq',0)<=序号:
                下标=位
        return 下标

    def 加载更早回调(自身,内存里还有):
        '给子组件一个不带参数的加载钩子'
        def 加载():
            '再要一页更早历史'
            return 自身._加载更早(内存里还有)
        return 加载

    def _加载更早(自身,内存里还有):
        '先吃已在内存的前缀，没有再向会话要一页'
        if not 内存里还有:
            加载=自身.属性.get('loadOlder')
            if not callable(加载) or not 加载():
                return False
        自身.历史节点限额+=历史页节点数
        自身.刷新()
        return True

    def _同步索引(自身,能力,搜索布局):
        '第一次立刻索引，之后按上游间隔节流'
        if not 自身.索引已初始化:
            自身.索引已初始化=True
            if 自身.索引.更新(搜索布局):
                自身.索引修订+=1
            return
        if 自身.索引定时 is not None:
            return
        def 到点():
            '节流到点后按最新布局更新索引'
            自身.索引定时=None
            if 自身.索引.更新(搜索布局):
                自身.索引修订+=1
                自身.更新()
        自身.索引定时=排期(搜索节流毫秒,到点)

    def _请求编号(自身,完整):
        '按出现顺序给助手请求和压缩请求编号，并累计用量'
        #助手节点和助手请求按回合加步号对齐
        按步助手={}
        for 节点 in 完整.get('eventNodes') or []:
            if isinstance(节点,dict) and 节点.get('kind')=='assistant' and 节点.get('step',0)>0:
                按步助手[str(节点.get('turn'))+'\u0000'+str(节点.get('step'))]=节点
        按步请求={}
        for 请求 in 完整.get('requests') or []:
            if isinstance(请求,dict) and 请求.get('purpose')=='assistant':
                按步请求[str(请求.get('turn'))+'\u0000'+str(请求.get('step'))]=请求
        #按开始序号排序；没有对应请求的助手步也插进去
        有序=[]
        for 请求 in 完整.get('requests') or []:
            if not isinstance(请求,dict):
                continue
            节点=None
            if 请求.get('purpose')=='assistant':
                节点=按步助手.get(str(请求.get('turn'))+'\u0000'+str(请求.get('step')))
            有序.append(请求位(序号=请求.get('startSeq') or 0,请求=请求,节点=节点))
        for 键,节点 in 按步助手.items():
            if 键 not in 按步请求:
                有序.append(请求位(序号=节点.get('seq') or 0,请求=None,节点=节点))

        def 按序号(项):
            '开始序号'
            return 项.序号

        有序.sort(key=按序号)
        #普通请求写成一步一行并累计用量；压缩请求单独成组
        编号=[]
        累计=None
        for 位,项 in enumerate(有序):
            请求=项.请求
            节点=项.节点
            用量=请求用量(None if not isinstance(请求,dict) else 请求.get('usage'))
            if 用量 is None and isinstance(节点,dict):
                用量=请求用量(节点.get('usage'))
            累计=加用量(累计,用量)
            if not isinstance(请求,dict) or 请求.get('purpose')!='compaction':
                回合=None if not isinstance(请求,dict) else 请求.get('turn')
                步号=None if not isinstance(请求,dict) else 请求.get('step')
                if 回合 is None and isinstance(节点,dict):
                    回合=节点.get('turn')
                if 步号 is None and isinstance(节点,dict):
                    步号=节点.get('step')
                if 回合 is None or 步号 is None:
                    continue
                行={
                    'seq':项.序号,
                    'turn':回合,
                    'step':步号,
                    'group':'第 '+str(步号)+' 步',
                    'number':位+1,
                    'status':请求.get('status') if isinstance(请求,dict) and 请求.get('status') is not None else ('error' if isinstance(节点,dict) and 节点.get('interrupted') else 'complete'),
                }
                if isinstance(请求,dict):
                    for 键 in ('startedAt','completedAt','error','errorCode','retry','maxRetries','retryDelayMs','requestConfig'):
                        if 请求.get(键) is not None:
                            行[键]=请求[键]
                    if 请求.get('resultSeq') is not None:
                        行['resultSeq']=请求['resultSeq']
                    提供=(请求.get('providerMetadata') or {}).get('provider') if isinstance(请求.get('providerMetadata'),dict) else None
                    模型=(请求.get('providerMetadata') or {}).get('model') if isinstance(请求.get('providerMetadata'),dict) else None
                else:
                    提供=None
                    模型=None
                if 提供 is None and isinstance(节点,dict) and isinstance(节点.get('providerMetadata'),dict):
                    提供=节点['providerMetadata'].get('provider')
                if 模型 is None and isinstance(节点,dict) and isinstance(节点.get('providerMetadata'),dict):
                    模型=节点['providerMetadata'].get('model')
                if isinstance(节点,dict) and 节点.get('requestConfig') is not None and 行.get('requestConfig') is None:
                    行['requestConfig']=节点['requestConfig']
                if isinstance(节点,dict) and 行.get('completedAt') is None and not isinstance(请求,dict):
                    行['completedAt']=节点.get('time')
                if isinstance(节点,dict) and 行.get('resultSeq') is None:
                    行['resultSeq']=节点.get('seq')
                if 提供 is not None:
                    行['provider']=提供
                if 模型 is not None:
                    行['model']=模型
                if 用量 is not None:
                    行['usage']=用量
                if 累计 is not None:
                    行['cumulativeUsage']=累计
                编号.append(行)
                continue
            行={
                'seq':请求.get('startSeq'),
                'turn':请求.get('turn'),
                'step':0,
                'group':'压缩 '+str(请求.get('startSeq')),
                'number':位+1,
                'purpose':'compaction',
                'status':请求.get('status'),
                'startedAt':请求.get('startedAt'),
                'completedAt':请求.get('completedAt'),
            }
            if 请求.get('error') is not None:
                行['error']=请求['error']
            if 请求.get('errorCode') is not None:
                行['errorCode']=请求['errorCode']
            if 请求.get('status')!='running':
                行['resultSeq']=请求.get('startSeq')
            元=请求.get('providerMetadata') if isinstance(请求.get('providerMetadata'),dict) else {}
            if 元.get('provider') is not None:
                行['provider']=元['provider']
            if 元.get('model') is not None:
                行['model']=元['model']
            if 请求.get('requestConfig') is not None:
                行['requestConfig']=请求['requestConfig']
            if 用量 is not None:
                行['usage']=用量
            if 累计 is not None:
                行['cumulativeUsage']=累计
            编号.append(行)
        return 编号
