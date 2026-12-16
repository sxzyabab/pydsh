from dataclasses import dataclass as 数据类
from .异常 import 模型设置错误

__all__=[
    '欢迎通知设置命名空间','欢迎通知确认字段','欢迎通知版本','欢迎通知变了','解码欢迎节',
    '欢迎通知状态','欢迎通知快照','欢迎通知存储',
]

欢迎通知设置命名空间='ui-settings-general'#产品级界面引导事实的耐久设置域
欢迎通知确认字段='welcomeNoticeVersion'#记下用户已确认到哪一版欢迎说明
欢迎通知版本='2026-09-28.1'#欢迎说明实质变化时才提升；确认按精确相等比较
欢迎通知变了='model-settings/welcome/changed'#欢迎通知快照每次写入后广播

def 解码欢迎节(节):
    '对象节原样收下。坏值当成空节，引导视为尚未确认'
    if type(节) is dict:
        return 节
    return {}


@数据类
class 欢迎通知状态:
    '欢迎通知确认的一份宿主快照'
    状态:str='idle'
    已确认:bool=False
    错误:object=None


class 欢迎通知快照:
    '欢迎通知快照的唯一所有者。每次写入后广播一次'

    def __init__(自身,上下文):
        '状态就长在存储上'
        自身.上下文=上下文
        自身.状态=欢迎通知状态()

    def 读快照(自身):
        '当前快照。两次变化之间是同一个对象'
        return 自身.状态

    def 订欢迎通知(自身,监听):
        '欢迎通知快照换一份就通知。广播不带载荷，监听直收'
        return 自身.上下文.监听(欢迎通知变了,监听)

    def 改(自身,函数):
        '在原快照上改，再广播'
        函数(自身.状态)
        自身.上下文.广播(欢迎通知变了)


class 欢迎通知存储:
    '跟着欢迎设置域，把确认写回宿主'
    def __init__(自身,上下文,作用域):
        '空闲快照，还没跟随'
        自身.上下文=上下文
        自身.作用域=作用域
        自身.存储=欢迎通知快照(上下文)
        自身.保存中=False
        自身.跟随=None

    def 加载(自身):
        '开始跟随作用域，并发布当前答案'
        if 自身.跟随 is None:
            自身.跟随=自身.上下文.configForms.订变化(自身.派生)
        自身.派生()

    def 确认(自身):
        '把当前欢迎通知版本写进作用域。写完后宿主里有这条确认才算成功'
        自身.保存中=True
        def 标保存(状态):
            '进入保存，清掉上一次错误'
            状态.状态='saving'
            状态.错误=None
        自身.存储.改(标保存)
        try:
            自身.作用域.set(欢迎通知确认字段,欢迎通知版本)
        finally:
            自身.保存中=False
        自身.派生()
        已确认=自身.存储.读快照().已确认
        if 已确认 is not True:
            def 标失败(状态):
                '确认没有留在宿主里'
                状态.状态='error'
                状态.错误='the acknowledgement did not persist'
            自身.存储.改(标失败)
        return 已确认

    def 拆除(自身):
        '停止跟随作用域'
        if 自身.跟随 is not None:
            自身.跟随()
            自身.跟随=None

    def 派生(自身):
        '按作用域状态发布确认与否。保存进行中不覆盖'
        if 自身.保存中:
            return
        范围=自身.作用域.读描述()
        状态名=范围['status']
        if 状态名=='loading':
            def 标加载(状态):
                '作用域还在加载'
                状态.状态='loading'
                状态.错误=None
            自身.存储.改(标加载)
            return
        if 状态名=='unavailable':
            def 标不可用(状态):
                '欢迎确认设置不可用'
                状态.状态='error'
                状态.已确认=False
                状态.错误='welcome acknowledgement settings are unavailable'
            自身.存储.改(标不可用)
            return
        if 状态名=='ready':
            值=None
            if 'value' in 范围:
                值=范围['value']
            已确认=False
            if type(值) is dict and 欢迎通知确认字段 in 值:
                已确认=值[欢迎通知确认字段]==欢迎通知版本
            def 标就绪(状态):
                '按字段是否等于当前版本'
                状态.状态='ready'
                状态.已确认=已确认
                状态.错误=None
            自身.存储.改(标就绪)
            return
        raise 模型设置错误('unexpected welcome settings status')
