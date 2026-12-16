'讨论列表和编辑框'
from pywebbridge.元素 import button,div,li,span,textarea,ul
from ..样式_时间线 import 样式模块

__all__=['讨论列表','讨论编辑']


def 讨论列表(批注表):
    '已有的讨论。回复靠左一条边'
    if len(批注表)==0:
        return ul({'class':'timeline-annotation-list','data-dsh-css':样式模块},
            li({'class':'timeline-muted','data-dsh-css':样式模块},'暂无讨论'))
    项列=[]
    for 批注 in 批注表:
        if 批注['reply'] is None:
            态文='待回复'
        else:
            态文='已回复'
        子节点=[
            div({'class':'timeline-annotation-heading','data-dsh-css':样式模块},
                span({},'你'),
                span({},态文),),
            div({},批注['text']),
        ]
        if 批注['reply'] is not None:
            子节点.append(div({'class':'timeline-annotation-reply','data-dsh-css':样式模块},
                '智能体'+'：'+批注['reply']['text']))
        if 'control' in 批注:
            子节点.append(div({'class':'timeline-muted','data-dsh-css':样式模块},
                _控制说明(批注['control'])))
        项列.append(li({'class':'timeline-annotation','data-dsh-css':样式模块},*子节点))
    return ul({'class':'timeline-annotation-list','data-dsh-css':样式模块},*项列)


def 讨论编辑(草稿,变更,发送):
    '草稿和发送。忙的时候按钮不可用'
    文本=草稿.get('text') or ''

    def 关掉(_事件=None):
        '收起编辑器，文字先留着'
        变更({'open':False})

    确定属性={'type':'button','class':'timeline-primary','data-dsh-css':样式模块}
    #假值写进 disabled 也会变成真，因为桥用 setAttribute
    if 草稿.get('busy') is True or 文本.strip()=='':
        确定属性['disabled']=True

    def 输入了(事件=None):
        '发送钮跟正文是否为空走。整页重铺会丢掉焦点'
        目标=getattr(事件,'target',None)
        if 目标 is None:
            return
        正文=getattr(目标,'value','') or ''
        变更({'text':正文})
        按钮=目标.parentNode.查询元素('.timeline-primary')
        if 按钮 == None:
            return
        if 草稿.get('busy') is True or 正文.strip()=='':
            按钮.setAttribute('disabled','true')
        else:
            按钮.removeAttribute('disabled')

    def 点击_发送按钮(_事件=None):
        '交给外面保存'
        发送()

    return div({'class':'timeline-annotation-editor','data-dsh-css':样式模块},
        textarea({
            'placeholder':'描述问题、提出疑问，或请求添加工作…',
            '输入中时':输入了,
        },文本),
        div({},
            button({'type':'button','被点击时':关掉},'取消'),
            button(确定属性,'发送给智能体'),),)
