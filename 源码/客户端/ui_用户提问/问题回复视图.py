'右侧的迟到回复气泡。读不懂的正文退回模型看到的文本'
from __future__ import annotations
lazy from datetime import datetime
lazy from pywebbridge.元素 import button,dd,div,dl,dt,li,p,span,text,ul
lazy from ..ui_基础界面组件 import 复制反馈毫秒#复制反馈时长
lazy from ..样式工具 import 剪贴板工具#复制
lazy from ...工具.线程调度 import 线程调度器#复制定时走进程内定时堆
lazy from ..ui_基础界面组件 import (
    描边图标集,具名图标)
lazy from ..ui_基础界面组件 import 组件
lazy from .问题回复 import 回复答案值,回复数据
lazy from .样式_问题回复视图 import 样式模块,所有样式

__all__=['问题回复视图','复制动作','所有样式']


def 样式(类名:str)->dict:
    '官方类名加上本模块'
    return {'class':类名,'data-dsh-css':样式模块}


def 格式时刻(毫秒:int)->str:
    '''毫秒时间戳收成本地时:分。
    原先按浏览器 Intl 的 24 小时制取，现在按宿主本地时区取，两者在本地部署下一致。'''
    return datetime.fromtimestamp(毫秒/1000).strftime('%H:%M')


def 摘要文(数据:回复数据)->str:
    '收起时的一行摘要：每题的值拼起来，全空就是已跳过'
    值=[]
    for 问题 in 数据.问题:
        值.extend(回复答案值(数据,问题.编号))
    if len(值)==0:
        return '已跳过'
    return ', '.join(值)


class 复制动作(组件):
    '复制按钮与它的一秒反馈。整颗按钮每轮重算，反馈状态留实例'
    __样式表__=所有样式
    必需份额=('取文本',)

    def __init__(自身,属性:dict):
        '本地只有复制反馈与还没到点的定时'
        super().__init__(属性)
        自身.已复制=False
        自身.定时=None

    def 渲染(自身)->object:
        '已复制换成勾，否则是复制'
        属性={
            'type':'button',
            'class':'action',
            'data-dsh-css':样式模块,
            'aria-label':自身.提示句(),
            '被点击时':自身.点击_复制按钮,
        }
        if 自身.已复制:
            return button(属性,描边图标集.勾描边({}))
        return button(属性,描边图标集.复制描边({}))

    def 提示句(自身)->str:
        '复制按钮的可读名'
        if 自身.已复制:
            return '复制成功'
        return '复制'

    def 点击_复制按钮(自身,事件:object=None):
        '把这条回复的文本写进剪贴板。写不进去就什么都不显示'
        if 自身.已复制:
            return
        文本=自身.属性['取文本']()
        if 剪贴板工具.写剪贴板(文本) is not True:
            return
        自身.已复制=True
        自身.刷新()
        if 自身.定时 is not None:
            自身.定时()
        自身.定时=线程调度器.排期(复制反馈毫秒,自身.恢复)

    def 恢复(自身):
        '到点回到复制图标'
        自身.定时=None
        自身.已复制=False
        自身.刷新()

    def 拆除(自身):
        '先清定时，再走外壳'
        if 自身.定时 is not None:
            自身.定时()
            自身.定时=None
        super().拆除()


class 问题回复视图(组件):
    '一条已结算回复。展开状态留实例，整行每轮由描述重建'
    __样式表__=所有样式
    必需份额=('node',)

    def __init__(自身,属性:dict):
        '记下节点键，换到另一条消息时把展开收回去'
        super().__init__(属性)
        自身.节点键=None
        自身.展开=False

    def 数据(自身)->回复数据:
        '聊天节点上的回复数据。只读字段'
        return 自身.属性['node']['data']

    def 渲染(自身)->object:
        '换到另一条消息就把展开收回去，再把整行算出来'
        键=自身.属性['node']['key']
        if 键!=自身.节点键:
            自身.节点键=键
            自身.展开=False
        数据=自身.数据()
        return div({
            'class':'row',
            'data-dsh-css':样式模块,
            'data-question-reply':str(数据.调用标识),
            'data-reply-outcome':str(数据.结果),
            'role':'group',
            'aria-label':'回答先前等待中的问题',
        },div(样式('bubble'),*自身.气泡子(数据)),
            div(样式('actions'),
                span(样式('time'),text(格式时刻(数据.时刻))),
                自身.取坑('复制')))

    def 子组件(自身)->tuple:
        '复制按钮有自己的一秒反馈，所以是子组件'
        return (('复制',复制动作,{'取文本':自身.复制文本}),)

    def 气泡子(自身,数据:回复数据)->list:
        '收起时只留标签和摘要。展开后列出每道题'
        #收起时按钮只带摘要
        标签='回答先前等待中的问题'
        开关文='收起问题详情' if 自身.展开 else '展开问题详情'
        箭头=描边图标集.下箭头({}) if 自身.展开 else 具名图标.右chevron14({})
        箭头框=样式('caret')
        箭头框['aria-hidden']='true'
        钮子=[
            span(样式('labelRow'),
                span(箭头框,箭头),
                span(样式('label'),text(标签))),
        ]
        if not 自身.展开:
            钮子.append(span(样式('summary'),text(摘要文(数据))))
        开钮=button({
            'type':'button',
            'class':'toggle',
            'data-dsh-css':样式模块,
            'aria-expanded':'true' if 自身.展开 else 'false',
            'aria-label':标签+' · '+开关文,
            '被点击时':自身.点击_开关,
        },*钮子)
        子=[开钮]
        if not 自身.展开:
            return 子

        #没有结构化问题时只放原文
        if len(数据.问题)==0:
            子.append(p(样式('text'),text(数据.文本)))
            return 子

        #每道题带选项和回答
        题块=[]
        for 问题 in 数据.问题:
            题子=[]
            if 问题.眉题 is not None and 问题.眉题!='' and 问题.眉题!=问题.题干:
                题子.append(span(样式('header'),text(问题.眉题)))
            题子.append(span(样式('questionText'),text(问题.题干)))
            if 问题.细节 is not None and 问题.细节!='':
                题子.append(span(样式('detail'),text(问题.细节)))
            if len(问题.选项)>0:
                条列=[]
                for 选项 in 问题.选项:
                    if 选项.说明 is not None and 选项.说明!='':
                        条列.append(li({'data-dsh-css':样式模块},
                            text(选项.标签+' — '+选项.说明)))
                    else:
                        条列.append(li({'data-dsh-css':样式模块},text(选项.标签)))
                题子.append(ul(样式('options'),*条列))
            值=回复答案值(数据,问题.编号)
            答案文='已跳过' if len(值)==0 else ', '.join(值)
            题块.append(div({'data-dsh-css':样式模块},
                dt(样式('question'),*题子),
                dd(样式('answer'),
                    span(样式('answerLabel'),text('回答：')),
                    text(答案文))))
        子.append(dl(样式('details'),*题块))
        return 子

    def 点击_开关(自身,事件:object=None):
        '展开或收起详情'
        自身.展开=not 自身.展开
        自身.刷新()

    def 复制文本(自身)->str:
        '按展开后的样子拼每道题和答案。气泡开没开都不影响文本'
        数据=自身.数据()
        if len(数据.问题)==0:
            return 数据.文本
        块表=[]
        for 问题 in 数据.问题:
            值=回复答案值(数据,问题.编号)
            标题=问题.题干
            if 问题.眉题 is not None and 问题.眉题!='' and 问题.眉题!=问题.题干:
                标题=问题.眉题+' — '+问题.题干
            if len(值)==0:
                答案='已跳过'
            else:
                答案='回答：'+', '.join(值)
            块表.append(标题+'\n'+答案)
        return '\n\n'.join(块表)
