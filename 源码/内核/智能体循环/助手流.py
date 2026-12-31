from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from ...基础设施.通用工具 import 当前毫秒
lazy from ...模型后端.llm import 助手流累积器,块组装器,标识构造工具

__all__=('助手流尝试',)

class 助手流尝试:
    '把一次模型尝试折成一条紧凑流外加有序瞬态帧'
    def __init__(自身,会话号:str,尝试号:int,下一修订:可调用,轮次:int,步骤:int,发出:可调用):
        '铸造尝试身份。会话号只进这条生命周期里的尝试 id'
        自身._累积器=助手流累积器()
        自身._组装器=块组装器()
        自身._下标=0
        自身._终端=False
        自身._下一修订=下一修订
        自身.轮次=轮次
        自身.步骤=步骤
        自身._发出=发出
        自身.尝试标识=标识构造工具.尝试标识(f'{会话号}:{尝试号}')

    @property
    def 已结束(自身)->bool:
        '这次已开始的尝试是否已发出终端帧'
        return 自身._终端

    def 开始(自身):
        '在首个送达块之前发布开场标记'
        自身._发出({
            'type':'start',
            'attemptId':自身.尝试标识,
            'revision':自身._下一修订(),
            'turn':自身.轮次,
            'step':自身.步骤,
        })

    def 推入(自身,流块:object):
        '每个块快照一次，再喂给耐久紧凑、组装与实时发布'
        带时=自身._累积器 << {'time':当前毫秒(),'chunk':流块}
        自身._组装器 << 带时['chunk']
        下标=自身._下标
        自身._下标=下标+1
        自身._发出({
            'type':'chunk',
            'attemptId':自身.尝试标识,
            'revision':自身._下一修订(),
            'index':下标,
            'time':带时['time'],
            'chunk':带时['chunk'],
        })

    def 落定(自身,事件类型:str,追加:可调用):
        '耐久事件提交成功后才发终端帧；提交失败先发放弃'
        try:
            序号=追加()
        except BaseException:
            自身.放弃()
            raise
        自身._终端=True
        自身._发出({
            'type':'end',
            'attemptId':自身.尝试标识,
            'revision':自身._下一修订(),
            'index':自身._下标,
            'outcome':{'kind':'committed','eventType':事件类型,'seq':序号},
        })

    def 放弃(自身):
        '无法提交耐久尝试事件时发布放弃'
        自身._终端=True
        自身._发出({
            'type':'end',
            'attemptId':自身.尝试标识,
            'revision':自身._下一修订(),
            'index':自身._下标,
            'outcome':{'kind':'abandoned'},
        })

    @property
    def 流(自身)->list:
        '最终耐久事件用的精确紧凑流'
        return list(自身._累积器.快照())

    def 块列表(自身)->list:
        '同一批块得到的规范完成消息块'
        return 自身._组装器.块列表()

    def 中断块列表(自身)->list:
        '取消打断尝试时的安全可见前缀'
        return 自身._组装器.中断块列表()

    @property
    def 用量(自身)->object|None:
        '流中适配器最近报告的用量'
        return 自身._组装器.用量

    @property
    def 结束(自身)->object:
        '终端原因；流省略时默认 stop'
        return 自身._组装器.结束

    @property
    def 回放状态(自身)->object|None:
        '终端 finish 记录携带的重放状态'
        return 自身._组装器.回放状态
