'时、分、秒三列的面板。光标与草稿由业主持有，这里只按它们交出描述'
from pywebbridge.元素 import div
from ..任务.任务时刻 import 秒精度
from .选择器弹出 import 选择器面板
from ..样式_时钟选择 import 样式模块,所有样式

__all__=['时钟面板','底时钟','时钟列','所有样式']

时钟列=[
    {'label':'时','count':24},
    {'label':'分','count':60},
    {'label':'秒','count':60},
]

def 补选项(数量):
    '从 00 排到数量减一'
    列=[]
    序=0
    while 序<数量:
        文=str(序)
        if len(文)<2:
            文='0'+文
        列.append(文)
        序=序+1
    return 列

def 底时钟(值):
    '没有完整时钟就从午夜起'
    秒=秒精度(值 or '')
    if len(秒)==8 and 秒[2]==':' and 秒[5]==':':
        return 秒
    return '00:00:00'

def 时钟面板(值,锚名,光标,要秒,改光标,选时间):
    '三列选项，位置由业主写在触发钮上的锚名给出'
    列=时钟列 if 要秒 else 时钟列[:2]
    底=底时钟(值)
    已选=[底[0:2],底[3:5],底[6:8]]
    列节点=[]
    序=0
    for 项 in 列:
        选项=补选项(项['count'])
        行列表=[]
        下标=0
        for 文 in 选项:
            行列表.append(div({
                'role':'option',
                'class':'option selected' if 文==已选[序] else 'option',
                'data-dsh-css':样式模块,
                'aria-selected':'true' if 文==已选[序] else 'false',
                'tabIndex':0 if 光标['column']==序 and 光标['index']==下标 else -1,
                '被点击时':绑选(序,文,已选,选时间),
                '键按下时':绑键(序,文,下标,len(选项),列,已选,光标,改光标,选时间),
            },文))
            下标=下标+1
        列节点.append(div({
            'role':'listbox',
            'aria-label':项['label'],
            'class':'column',
            'data-dsh-css':样式模块,
        },*行列表))
        序=序+1
    return 选择器面板(锚名,'时间','clock',样式模块,*列节点)

def 绑选(序,文,已选,选时间):
    '每一行配一个只认自己时刻的点击回调'
    def 点击_时钟项(事件=None):
        '选中这一格'
        下一=list(已选)
        下一[序]=文
        选时间(':'.join(下一))
    return 点击_时钟项

def 绑键(序,文,下标,总数,列,已选,光标,改光标,选时间):
    '每一行配一个按键回调。回车选中，左右换列，上下移动'
    def 键(事件):
        '这一格的键盘处理'
        if 事件.key=='Enter' or 事件.key==' ':
            事件.preventDefault()
            下一=list(已选)
            下一[序]=文
            选时间(':'.join(下一))
            return
        if 事件.key=='ArrowLeft' or 事件.key=='ArrowRight':
            事件.preventDefault()
            目标=序+(1 if 事件.key=='ArrowRight' else -1)
            if 目标<0 or 目标>=len(列):
                return
            改光标({'column':目标,'index':min(下标,列[目标]['count']-1)})
            return
        if 事件.key=='Home' or 事件.key=='End':
            事件.preventDefault()
            改光标({'column':序,'index':0 if 事件.key=='Home' else 总数-1})
            return
        if 事件.key!='ArrowDown' and 事件.key!='ArrowUp':
            return
        事件.preventDefault()
        步=1 if 事件.key=='ArrowDown' else -1
        改光标({'column':序,'index':min(max(下标+步,0),总数-1)})
    return 键
