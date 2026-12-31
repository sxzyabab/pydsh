'完成回答下面的卡片框架：标题、折叠说明，以及种类正文或只剩暂不需要'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import unicodedata
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,footer,p,section,span,strong,text
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_基础界面组件 import 基础界面错误
lazy from ...交互.操作卡片 import 正文变了,操作卡片视图,操作卡片提案
lazy from .注册表 import 正文表读取
lazy from .样式_卡片 import 样式模块,所有样式

__all__=['本轮卡片','卡片标题','卡片状态段','折叠文本','操作卡片','操作卡片尾']

会话投影变了='session/projections-invalidated'#会话投影作废时广播，界面按名字订阅


@数据类(frozen=True)
class 本轮卡片:
    '''这一回合要显示的那一张卡片：提案与它已记录的决定。

    两者都是会话投影交来的线协议载荷，键名就是线上名，这里原样带住不换形态。'''
    提案:object=None
    决定:object=None

    @staticmethod
    def 回合可显示(轮次:object)->bool:
        '这一回合有结束，并且收尾数据里的 closing 不是空'
        if not isinstance(轮次,dict) or 轮次.get('end') is None:
            return False
        数据=轮次.get('data')
        if 数据 is None or not hasattr(数据,'get'):
            return False
        回合尾=数据.get('turn-tail')
        return isinstance(回合尾,dict) and 回合尾.get('closing') is not None

    @classmethod
    def 从投影(类,视图:操作卡片视图|None,轮次号:object)->本轮卡片:
        '一轮最多一张。多张时取调用标识最小的那张，并带上它已记录的决定'
        if 视图 is None:
            return 类()
        提案=None
        for 候选 in 视图.提案:
            if 候选.轮次!=轮次号:
                continue
            if 提案 is None or str(候选.调用标识)<str(提案.调用标识):
                提案=候选
        if 提案 is None:
            return 类()
        决定=视图.决定于(提案.调用标识)
        return 类(提案=提案,决定=决定)

    def 有卡片(自身)->bool:
        '这一轮有没有要显示的卡片'
        return 自身.提案 is not None

    def 卡片标识(自身)->str:
        '标识带上调用标识：换一张卡片就换实例，不继承上一张的回执状态'
        return '卡片'+str(自身.提案.调用标识)


class 卡片标题(strong):
    '卡片摘要里的标题行。每轮随描述重建，文字由卡片给'
    def __init__(自身,标题:str):
        '标题文字原样交给这一行'
        super().__init__({'class':'title','data-dsh-css':样式模块},text(标题))


class 卡片状态段(p):
    '卡片正文里的一句状态。状态与错误各一句，角色决定读屏语气'
    def __init__(自身,文本:str,角色:str):
        '角色是 status 或 alert'
        super().__init__({'class':'status','data-dsh-css':样式模块,'role':角色},text(文本))


class 折叠文本(组件):
    '不量布局。宽字按两个拉丁字母宽，大约两行后折叠'
    __样式表__=所有样式
    必需份额=('text','expandLabel','collapseLabel')
    已分配编号=0#段落标识序号，全类共用一份，折叠按钮的 aria-controls 靠它唯一

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记展开状态与段落标识'
        合并=dict(属性) if isinstance(属性,dict) else {}
        合并.update(关键字参数)
        super().__init__(合并)
        自身.展开=False
        折叠文本.已分配编号=折叠文本.已分配编号+1
        自身.标识='action-card-fold-'+str(折叠文本.已分配编号)

    @staticmethod
    def 计算预览(文本:str)->str|None:
        '''空白收成单空格，超过约两行就截断并加省略号。短文不截。

        宽度按拉丁字母计，260 个字母宽约两行卡片正文。'''
        折叠宽度=260
        紧凑=' '.join(文本.split())
        宽度=0
        for 下标,字 in enumerate(紧凑):
            if unicodedata.combining(字)!=0 or 字 in '\ufe0e\ufe0f\u200d':
                continue#组合记号与零宽连接符跟着前一个字，不单独计宽
            宽度=宽度+(2 if unicodedata.east_asian_width(字) in ('W','F') else 1)
            if 宽度>折叠宽度:
                return 紧凑[:下标].rstrip()+'…'
        return None

    def 渲染(自身)->object:
        '段落与折叠按钮，两者同一层。被截断时才补上切换按钮'
        属性=自身.属性
        文本值=str(属性['text'])
        省略=自身.计算预览(文本值)
        段落文=文本值 if 自身.展开 or 省略 is None else 省略
        子=[p({
            'id':自身.标识,
            'class':'text',
            'data-dsh-css':样式模块,
        },text(段落文))]
        if 省略 is not None:
            子.append(button({
                'type':'button',
                'class':'toggle',
                'data-dsh-css':样式模块,
                'aria-controls':自身.标识,
                'aria-expanded':'true' if 自身.展开 else 'false',
                '被点击时':自身.点击_切换按钮,
            },text(str(属性['collapseLabel'] if 自身.展开 else 属性['expandLabel']))))
        return div({'data-dsh-css':样式模块},*子)

    def 点击_切换按钮(自身,事件:object=None):
        '展开或收起'
        自身.展开=not 自身.展开
        自身.刷新()


class 操作卡片(组件):
    '有登记种类时外框只交坑，否则用自带正文'
    __样式表__=所有样式
    必需份额=('proposal','act','操作卡片')
    __监听事件__=(正文变了,会话投影变了)#正文表登记或卸下、决定换阶段，这一张都要换自己

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记认出过的正文工厂，以及这一轮的回执状态'
        合并=dict(属性) if isinstance(属性,dict) else {}
        合并.update(关键字参数)
        super().__init__(合并)
        自身.正文工厂=None
        自身.正文类=None
        自身.正文自带份额={}
        自身.待定=False
        自身.错误=None

    def 读提案(自身)->操作卡片提案|None:
        '这一张的提案。缺席按空表'
        return 自身.属性.get('proposal')

    def 子组件(自身):
        '''折叠说明，以及有登记时的种类正文。

        声明写成生成器：正文的份额里要嵌折叠说明的坑，而那个坑要等渲染器把前一项
        安放好才有。生成器让前一项先落地，下一项再取。'''
        提案=自身.读提案()
        yield ('折叠说明',折叠文本,{
            'text':'' if 提案.简介 is None else str(提案.简介),
            'expandLabel':'展开',
            'collapseLabel':'收起',
        })
        工厂=自身.读正文工厂(提案.动作)
        if 工厂 is None:
            return
        yield 自身.计算正文声明(提案,工厂)

    def 渲染(自身)->object:
        '卡片外框。正文在时它自己摆标题与折叠说明，不在时退回框架自带的正文'
        提案=自身.读提案()
        外框属性={
            'class':'card',
            'data-dsh-css':样式模块,
            'aria-label':'' if 提案.标题 is None else str(提案.标题),
        }
        if 自身.读正文工厂(提案.动作) is None:
            return section(外框属性,
                div({'class':'body','data-dsh-css':样式模块},*自身.计算兜底(提案)))
        正文坑=自身.取坑(自身.正文标识(提案))
        if 正文坑 == None:
            #正文已声明却没建出坑，说明渲染器与组件对不上，不能画成空白卡片
            raise 基础界面错误('操作卡片 的正文子组件没有坑')
        return section(外框属性,正文坑)

    def 正文标识(自身,提案:操作卡片提案)->str:
        '''正文的身份：动作、调用与决定阶段。

        阶段写进标识是父级声明自己换了内容的方式：换了阶段就是另一份正文，不继承旧状态。'''
        决定=自身.属性.get('decision')
        阶段=None if 决定 is None else 决定.阶段
        return '正文:'+str(提案.动作)+':'+str(提案.调用标识)+':'+str(阶段)

    def 读正文工厂(自身,动作:object)->object:
        '宿主登记的正文表。界面只读它，不另存一份'
        return 正文表读取.取渲染工厂(自身.属性['操作卡片'].读正文(),动作)

    def 计算正文声明(自身,提案:操作卡片提案,工厂:可调用)->tuple:
        '''正文这一次的子组件声明。

        正文表交回的是工厂而不是类：工厂先补上自己的服务份额再交实例，而子组件声明
        只认类。所以这里用第一份实例认出类并记下工厂补进来的那几项，此后由渲染器建实例。'''
        份额=自身.计算份额(提案)
        if 自身.正文工厂 is not 工厂:
            自身.正文工厂=工厂
            自身.正文类,自身.正文自带份额=正文表读取.认组件类(工厂,份额)
        return (自身.正文标识(提案),自身.正文类,{**自身.正文自带份额,**份额})

    def 计算份额(自身,提案:操作卡片提案)->dict:
        '''种类正文拿到的份额。

        act 已经绑上这张卡片的调用标识，正文只管给动词与载荷。
        summary 是标题与折叠说明，两者都由正文自己摆进它的布局。'''
        属性=自身.属性
        调用号=提案.调用标识

        def 执行(动词:object,载荷:object=None)->object:
            '把这张卡片的一次用户操作交给宿主'
            return 属性.get('act')(调用号,动词,载荷)

        return {
            'proposal':提案,
            'decision':属性.get('decision'),
            'sessionId':属性.get('会话标识'),
            'summary':自身.计算摘要(提案),
            'Folded':折叠文本,
            'act':执行,
        }

    def 计算摘要(自身,提案:操作卡片提案)->list:
        '标题与折叠说明。折叠说明的坑归本组件，正文只把它放进自己的布局'
        摘要=[卡片标题('' if 提案.标题 is None else str(提案.标题))]
        折叠坑=自身.取坑('折叠说明')
        if 折叠坑 != None:
            摘要.append(折叠坑)
        return 摘要

    def 计算兜底(自身,提案:操作卡片提案)->list:
        '框架自带的正文：摘要、阶段、错误与暂不需要。没有正文的种类用它'
        决定=自身.属性.get('decision')
        阶段=决定.阶段 if 决定 is not None else None
        子=自身.计算摘要(提案)
        if 阶段=='dismissed':
            子.append(卡片状态段('已忽略','status'))
        elif 阶段=='replaced':
            子.append(卡片状态段('已替换','status'))
        if 自身.错误 is not None:
            子.append(卡片状态段(自身.错误,'alert'))
        if 决定 is None:
            子.append(footer({'class':'footer','data-dsh-css':样式模块},
                button({
                    'type':'button',
                    'class':'toggle',
                    'data-dsh-css':样式模块,
                    'disabled':'' if 自身.待定 else None,
                    '被点击时':自身.点击_忽略按钮,
                },text('暂不需要'))))
        return 子

    def 点击_忽略按钮(自身,事件:object=None):
        '回执没回来或这次没被接受时，把原因写在卡片上'
        提案=自身.读提案()
        自身.待定=True
        自身.错误=None
        try:
            结果=自身.属性['act'](提案.调用标识,'dismiss')
            if 结果 is None:
                自身.错误='暂时无法确认结果，请重新连接并查看卡片状态后再重试'
            elif isinstance(结果,dict) and 结果.get('status') in ('refused','unconfirmed'):
                自身.错误='暂时无法执行，请到插件页面查看'
        except Exception:#连接断了也只知道结果没回来
            自身.错误='暂时无法确认结果，请重新连接并查看卡片状态后再重试'
        自身.待定=False
        自身.刷新()


class 操作卡片尾(组件):
    '回合以最终回答结束后，把这一轮的卡片放在回答下面'
    __样式表__=所有样式
    必需份额=('turn','会话标识','act','操作卡片','会话面')
    __监听事件__=(会话投影变了,)#卡片投影换了才知道这一轮有没有卡片

    def 读卡片投影(自身)->操作卡片视图|None:
        '这一会话的卡片投影。读发生在渲染时，不缓存'
        绑定=自身.属性['会话面'].binding(自身.属性['会话标识'])
        if 绑定 is None:
            return None
        return 绑定.session.projections.面('actionCards').取快照()

    def 当前卡片(自身)->本轮卡片:
        '这一轮该显示的提案与决定。没有就是不画'
        轮次=自身.属性.get('turn')
        if not isinstance(轮次,dict) or not 本轮卡片.回合可显示(轮次):
            return 本轮卡片()
        return 本轮卡片.从投影(自身.读卡片投影(),轮次.get('turn'))

    def 子组件(自身)->tuple:
        '有卡片时挂一张。卡片由渲染器实例化与更新，外壳只取它的坑'
        卡片=自身.当前卡片()
        if not 卡片.有卡片():
            return ()
        return ((卡片.卡片标识(),操作卡片,{
            'proposal':卡片.提案,
            'decision':卡片.决定,
            '会话标识':自身.属性['会话标识'],
            'act':自身.属性['act'],
            '操作卡片':自身.属性['操作卡片'],
        }),)

    def 渲染(自身)->object:
        '回合尾外壳。没卡片时交一个藏起的空壳，有卡片就交那张卡的坑'
        卡片=自身.当前卡片()
        if not 卡片.有卡片():
            return span({'hidden':''})
        return 自身.取坑(卡片.卡片标识())
