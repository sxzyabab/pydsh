'''待处理输入的两条队列，以及它们背后的耐久拼接历史。

队列按可变序列给出：`收件箱[下一步].append(消息)` 与 `del 收件箱[下一轮][0]`
各编译成一次 `agent/inbox/spliced`，坐标只收整数，不再模拟 JS 的 Number。
'''
from typing import NamedTuple
from ..智能体 import 下一轮,下一步,收件箱目标

__all__=(
    '收件箱投影定义','循环收件箱','队列视图',
)

class 位置(NamedTuple):
    '一条待处理消息落在哪个队列的第几位'
    队列:str
    序号:int

def _空收件箱状态(请求头=None):
    '标准 inbox 折叠初值'
    return {下一轮:[],下一步:[]}

def _应用收件箱投影(状态,事件):
    '重建待处理输入并拒绝无效耐久拼接历史'
    # 只折叠 agent/inbox/spliced，其它事件原样留下
    match 事件:
        case {'type':'agent/inbox/spliced'}:
            pass
        case _:
            return 状态
    拼接=事件['data']
    # 校验坐标与身份后再写出下一条队列状态
    try:
        目标=拼接['target']
        列表=状态[目标]#未知目标在这里 KeyError，正是想要的行为
        起点=拼接['start']
        删除数=拼接.get('removedCount',0)
        if not isinstance(起点,int) or isinstance(起点,bool) or 起点<0 or 起点>len(列表):
            raise ValueError(f'拼接起点 {起点!r} 越界')
        if not isinstance(删除数,int) or isinstance(删除数,bool) or 删除数<0 or 起点+删除数>len(列表):
            raise ValueError(f'拼接删除数 {删除数!r} 越界')
        下一批=list(列表)
        下一批[起点:起点+删除数]=list(拼接['inserted'])
        if 目标==下一轮:
            下一状态={下一轮:下一批,下一步:状态[下一步]}
        else:
            下一状态={下一轮:状态[下一轮],下一步:下一批}
        合在一起=下一状态[下一轮]+下一状态[下一步]
        身份列表=[消息['id'] for 消息 in 合在一起]
        if len(身份列表)!=len(set(身份列表)):
            重复=[身份 for 身份 in 身份列表 if 身份列表.count(身份)>1][0]
            raise ValueError(f'待处理消息 {重复!r} 重复出现')
        return 下一状态
    except (KeyError,ValueError) as 错误:
        raise ValueError(f'会话序号 {事件["seq"]} 处的收件箱拼接无法重放：{错误}') from 错误

def _收件箱视图(状态):
    '线值即折叠状态本身'
    return 状态

收件箱投影定义={
    'key':'inbox',
    'stateSchema':None,
    'init':_空收件箱状态,
    'apply':_应用收件箱投影,
    'wire':{'viewSchema':None,'view':_收件箱视图},
    'stateVersion':1,
}

class 队列视图:
    '一条待处理队列的可变序列视图。每次变更编译成一次耐久拼接'
    def __init__(自身,收件箱,目标):
        '绑定所属收件箱与队列名'
        自身.收件箱=收件箱
        自身.目标=目标

    def _列表(自身):
        '当前队列，直接读折叠状态'
        return 自身.收件箱.当前()[自身.目标]

    def _规范下标(自身,下标):
        '负下标从尾部数，越界直接抛'
        if isinstance(下标,bool) or not isinstance(下标,int):
            raise TypeError('收件箱视图下标必须是整数')
        长度=len(自身._列表())
        实际=下标+长度 if 下标<0 else 下标
        if 实际<0 or 实际>=长度:
            raise IndexError(下标)
        return 实际

    def __len__(自身):
        return len(自身._列表())

    def __iter__(自身):
        '按当前顺序迭代一份快照，变更不打断本轮迭代'
        return iter(list(自身._列表()))

    def __getitem__(自身,下标):
        '整数取一条，切片给一份新列表'
        列表=自身._列表()
        if isinstance(下标,slice):
            return 列表[下标]
        return 列表[自身._规范下标(下标)]

    def __setitem__(自身,下标,值):
        '整数换一条，切片换一段'
        if isinstance(下标,slice):
            起,止,步=下标.indices(len(自身))
            if 步!=1:
                raise IndexError('收件箱视图只支持连续切片')
            自身.收件箱._变更(自身.目标,起,止-起,list(值),True)
            return
        序号=自身._规范下标(下标)
        自身.收件箱._变更(自身.目标,序号,1,[值],True)

    def __delitem__(自身,下标):
        '整数删一条，切片删一段'
        if isinstance(下标,slice):
            起,止,步=下标.indices(len(自身))
            if 步!=1:
                raise IndexError('收件箱视图只支持连续切片')
            自身.收件箱._变更(自身.目标,起,止-起,[],True)
            return
        序号=自身._规范下标(下标)
        自身.收件箱._变更(自身.目标,序号,1,[],True)

    def append(自身,消息):
        '尾部追加一条'
        自身.收件箱._变更(自身.目标,len(自身),0,[消息],False)

    def insert(自身,序号,消息):
        '在指定位置插入一条；越界位置夹到两端'
        长度=len(自身)
        实际=序号 if 序号>=0 else 序号+长度
        实际=min(max(实际,0),长度)
        自身.收件箱._变更(自身.目标,实际,0,[消息],False)

    def extend(自身,消息列表):
        '尾部追加一批，一次提交'
        插入=list(消息列表)
        if len(插入)==0:
            return
        自身.收件箱._变更(自身.目标,len(自身),0,插入,False)

    def clear(自身):
        '清空本队列，标记为取消'
        自身.收件箱._变更(自身.目标,0,len(自身),[],True)

    def __repr__(自身):
        return f'队列视图({自身.目标},{len(自身)} 条)'

class 循环收件箱:
    '上游 ReactLoopInbox 的耐久实现'

    def __init__(自身,投影,会话,派发):
        '绑上投影、会话与派发'
        自身.投影=投影
        自身.会话=会话
        自身.派发=派发

    def __getitem__(自身,目标):
        '取一条队列的可变序列视图'
        if 目标 not in 收件箱目标:
            raise KeyError(目标)
        return 队列视图(自身,目标)

    @property
    def 下一轮队列(自身):
        '等待各自轮次的提示，只读快照'
        return list(自身.当前()[下一轮])

    @property
    def 下一步队列(自身):
        '等待下一个步骤边界的输入，只读快照'
        return list(自身.当前()[下一步])

    @property
    def 有待处理(自身):
        '任一待处理列表是否还有工作'
        状态=自身.当前()
        return len(状态[下一轮])>0 or len(状态[下一步])>0

    def 清空(自身):
        '耐久取消全部待处理输入，先清下一步再清下一轮'
        自身[下一步].clear()
        自身[下一轮].clear()

    def 领取(自身,目标,轮次):
        '取出并返回为一步提出的完整批次'
        领取批次=自身._变更(下一步,0,len(自身.下一步队列),[],False)
        if 目标==下一轮:#下一轮目标还要再消费队首一条
            领取批次.extend(自身._变更(下一轮,0,1,[],False))
        for 消息 in 领取批次:
            自身.派发.发出('agent/inbox/claimed',{'message':消息,'turn':轮次})
        return 领取批次

    def 追加(自身,目标,消息):
        '向待处理列表追加一条消息'
        自身[目标].append(消息)

    def 前置(自身,目标,消息):
        '向待处理列表前置一条消息'
        自身[目标].insert(0,消息)

    def 替换(自身,消息身份,新消息):
        '原地替换一条待处理消息'
        位置=自身.定位(消息身份)
        if 位置 is None:
            return False
        自身._变更(位置.队列,位置.序号,1,[新消息],True)
        return True

    def 移除(自身,消息身份):
        '移除一条待处理消息'
        位置=自身.定位(消息身份)
        if 位置 is None:
            return False
        自身._变更(位置.队列,位置.序号,1,[],True)
        return True

    def 定位(自身,消息身份):
        '在两个拥有列表中定位一个待处理身份'
        状态=自身.当前()
        for 目标 in (下一轮,下一步):
            下标=0
            for 消息 in 状态[目标]:
                if 消息['id']==消息身份:
                    return 位置(目标,下标)
                下标+=1
        return None

    def 当前(自身):
        '读取当前耐久投影状态'
        状态=自身.投影.状态(自身.会话,'inbox')
        if 状态 is None:
            raise RuntimeError(
                '智能体 "'+str(自身.会话.id)+'" 无法读取收件箱状态：它的投影登记未激活',
            )
        return 状态

    def _变更(自身,目标,起点,删除数,插入,丢弃移除):
        '提交一次规范化变更并发布其存活事件'
        # 先夹紧坐标；空变更不写事件
        状态=自身.当前()
        列表=状态[目标]
        if isinstance(起点,bool) or not isinstance(起点,int):
            raise TypeError('收件箱变更起点必须是整数')
        if isinstance(删除数,bool) or not isinstance(删除数,int):
            raise TypeError('收件箱变更删除数必须是整数')
        实际起点=min(max(起点,0),len(列表))
        实际删除=min(max(删除数,0),len(列表)-实际起点)
        if 实际删除==0 and len(插入)==0:
            return []
        # 模拟结果后查两条队列的消息身份，重复则拒绝
        候选=list(列表)
        候选[实际起点:实际起点+实际删除]=list(插入)
        if 目标==下一轮:
            合在一起=候选+list(状态[下一步])
        else:
            合在一起=list(状态[下一轮])+候选
        见过的消息身份=set()
        for 消息 in 合在一起:
            身份=消息['id']
            if 身份 in 见过的消息身份:
                raise ValueError('消息 "'+str(身份)+'" 已在待处理中')
            见过的消息身份.add(身份)
        # 写入拼接事件；丢弃时另发 discarded，插入另发 inserted
        结果标记='canceled' if 丢弃移除 and 实际删除>0 else None
        拼接={'target':目标,'start':实际起点,'inserted':插入}
        if 实际删除!=0:
            拼接['removedCount']=实际删除
        if 结果标记 is not None:
            拼接['outcome']=结果标记
        移除=list(列表[实际起点:实际起点+实际删除])
        事件=自身.会话.追加('agent/inbox/spliced',拼接)#追加会折叠投影
        if 丢弃移除:
            for 消息 in 移除:
                自身.派发.发出('agent/inbox/discarded',{'message':消息})
        for 消息 in 事件['data']['inserted']:
            自身.派发.发出('agent/inbox/inserted',{'message':消息})
        return 移除
