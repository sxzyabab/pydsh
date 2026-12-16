'''已消费工作账本折叠与领取交代判定。

事件按形状分派：模式匹配同时完成「是什么事件」与「字段齐不齐」，因此不再先取
type 再逐键查字典
'''
from dataclasses import dataclass as 数据类

__all__=('交代领取','折叠已消费工作')

@数据类(frozen=True)
class 已消费账本:
    '一轮日志折出的已消费工作。结束缺席时组回的字典不含 end'
    丢掉未运行:bool
    结束:object=None

    def 组字典(自身):
        '交给别的包时按原键组回。结束缺席则不含 end'
        结果={'droppedUnrun':自身.丢掉未运行}
        if 自身.结束 is not None:
            结果['end']=自身.结束
        return 结果

已交代原因={'blocked','aborted','interrupted','error'}

def 交代领取(原因):
    '''消费了输入但从未到达步骤的轮次，其结束是否交代那份输入。

    正常完成不交代：那一轮的输入已经变成了模型可见的历史
    '''
    match 原因:
        case {'kind':'completed'}:
            return False
        case _:
            return True

def 折叠已消费工作(事件列表):
    '把一份智能体日志或其拥有的后缀折成已消费工作账本'
    已进入步骤=set()
    已领取=set()
    打开=None
    结束=None
    丢掉未运行=False
    for 事件 in 事件列表:
        match 事件:
            case {'type':'turn/start','data':{'turn':轮次}}:
                打开=轮次
            case {'type':'step/start','data':{'turn':轮次}}:
                已进入步骤.add(轮次)
            case {'type':'agent/inbox/spliced','data':{'removedCount':删除数,'inserted':插入}}:
                #删除才动账；纯插入不改变领取
                if 删除数>0:
                    match 事件['data']:
                        case {'outcome':'canceled'}:
                            丢掉未运行=丢掉未运行 or len(插入)==0
                        case _ if 打开 is not None:
                            已领取.add(打开)
            case {'type':'turn/end','data':{'turn':轮次,'reason':原因}}:
                打开=None
                步骤命中=轮次 in 已进入步骤
                已进入步骤.discard(轮次)
                领取命中=轮次 in 已领取
                已领取.discard(轮次)
                if 步骤命中 or (领取命中 and 交代领取(原因)):
                    结束=事件
                    丢掉未运行=False
    return 已消费账本(丢掉未运行,结束).组字典()
