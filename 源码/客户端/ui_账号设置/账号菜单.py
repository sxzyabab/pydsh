'侧栏账号入口，以及本地决定的退出登录'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,span,text,元素
lazy from ..ui_基础界面组件 import path,svg
lazy from ..ui_基础界面组件 import 菜单
lazy from ..ui_基础界面组件 import 吐司
lazy from ..ui_基础界面组件 import 具名图标
lazy from ..ui_基础界面组件 import 组件
lazy from .登记环境 import 账号变了,主题变了,登录失效了,要登录了
lazy from .登出图标 import 门路径,箭头路径
lazy from .登录对话框 import 登录对话框
lazy from .登出对话框 import 登出对话框
lazy from .账号头像 import 账号头像工具
lazy from .账号须知 import 账号须知卡片,锚名 as 账号锚名
lazy from .账号菜单动作 import 账号菜单动作
lazy from .样式_账号菜单 import 样式模块,所有样式

__all__=['账号菜单','所有样式']


@数据类(frozen=True)
class 账号菜单材料:
    '这一轮按钮和菜单要用的账号、色板、登录态、标签和头像态'
    账号:object
    色板:str
    已登录:bool
    标签:object
    头像态:object


class 账号菜单(账号菜单动作, 组件):
    '侧栏上的账号按钮。设置打开的上升沿刷新一次账号'
    必需份额=('账号操作','主题','wide','settingsOpen')
    __样式表__=所有样式
    __监听事件__=(账号变了,主题变了,登录失效了,要登录了)

    def __init__(自身,属性:dict):
        '开合、通知计数与退出确认状态留在实例上'
        super().__init__(属性)
        自身.登录通知=0
        自身.过期通知=False
        自身.上次过期序号=None
        自身.上次要登录序号=None
        自身.设置曾开=False
        自身.打开=False
        自身.忙=False
        自身.退出影响=None
        自身.本轮坑名={}
        自身.本轮材料={}

    def 读本轮(自身)->账号菜单材料:
        '读一次账号、主题与两条登录事件序号，返回这一轮要用的材料'
        属性=自身.属性
        操作=属性['账号操作']
        #两条登录事件没有快照值，序号涨了才是它们触发的这一轮刷新
        过期序号=操作.读过期序号()
        if 自身.上次过期序号 is not None and 过期序号>自身.上次过期序号:
            自身.过期通知=True
        自身.上次过期序号=过期序号
        要登录序号=操作.读要登录序号()
        if 自身.上次要登录序号 is not None and 要登录序号>自身.上次要登录序号:
            自身.登录通知=自身.登录通知+1
        自身.上次要登录序号=要登录序号
        开着=属性.get('settingsOpen')
        if 开着 and not 自身.设置曾开:
            刷新=操作.刷新账号
            if 刷新 is not None:
                刷新()
        自身.设置曾开=开着
        账号=操作.读账号()
        if isinstance(账号,dict) is False:
            账号={}
        色板='light'
        主题=属性['主题'].取主题()
        活动=主题.get('active') if isinstance(主题,dict) else None
        if isinstance(活动,dict) and 活动.get('colorScheme') in ('light','dark'):
            色板=活动['colorScheme']
        视图=账号.get('view') if isinstance(账号.get('view'),dict) else None
        已登录=isinstance(视图,dict) and 视图.get('status')=='credential-stored'
        资料=账号.get('details')
        资料=资料.get('profile') if isinstance(资料,dict) else None
        if 资料 is None:
            标签=None
        elif 资料.get('status')=='ready':
            人=资料.get('value') if isinstance(资料.get('value'),dict) else {}
            标签=人.get('name') or 人.get('contact') or '已登录 DeepSeek'
        else:
            标签='已登录 DeepSeek'
        头像态=None
        if isinstance(账号.get('avatar'),dict):
            头像态=账号['avatar'].get('status') or ''
        return 账号菜单材料(
            账号=账号,色板=色板,已登录=已登录,标签=标签,头像态=头像态,
        )

    def 触发描述(自身,材料:账号菜单材料)->元素:
        '账号按钮。已登录画头像，未登录画省略图标；宽栏再接名字'
        属=自身.属性
        宽=属.get('wide') is True
        if 材料.已登录:
            头像子=(账号头像工具.账号头像({
                'avatar':材料.账号.get('avatar'),
                'avatarFailed':getattr(属['账号操作'],'头像失败',None),
            }),)
            头像节点=span({
                'class':'avatar',
                'data-dsh-css':样式模块,
                'data-avatar-status':材料.头像态,
            },*头像子)
        else:
            头像节点=span({'class':'avatar','data-dsh-css':样式模块},
                具名图标.省略16({'size':14}))
        子=[头像节点]
        if 宽:
            子.append(span({'class':'label','data-dsh-css':样式模块},
                text(材料.标签 or '更多')))
        return button({
            'type':'button',
            'class':'trigger',
            'data-dsh-css':样式模块,
            'data-collapsed':'false' if 宽 else 'true',
            'data-signed-out':'false' if 材料.已登录 else 'true',
            'aria-label':'账号菜单',
            'aria-haspopup':'menu',
            'aria-expanded':'true' if 自身.打开 else 'false',
            '被点击时':自身.切换,
        },*子,样式={'锚点名称':账号锚名})

    def 菜单条目(自身,已登录:bool)->list:
        '设置、反馈与登录或退出'
        条目=[
            {'id':'settings','label':'设置','icon':具名图标.设置16({'size':16})},
            {'id':'contact','label':'意见反馈','icon':具名图标.发送16({'size':16})},
        ]
        快捷=自身.属性.get('settingsShortcut')
        if 快捷 is not None:
            条目[0]['shortcut']=快捷
        if 已登录:
            条目.append({'id':'signout','label':'退出登录',
                'icon':span({'aria-hidden':'true'},svg({
                    'xmlns':'http://www.w3.org/2000/svg',
                    'width':'13.664',
                    'height':'13.571',
                    'viewBox':'0 0 14 14',
                    'fill':'none',
                    'aria-hidden':'true',
                },
                    path({'d':门路径,'fill':'currentColor'}),
                    path({'d':箭头路径,'fill':'currentColor'}),
                    样式={'position':'absolute','left':'1.168px','top':'1.214px'},
                ),样式={
                    'width':'16px',
                    'height':'16px',
                    'position':'relative',
                }),
                'disabled':自身.忙})
        else:
            条目.append({'id':'signin','label':'登录','icon':具名图标.用户16({'size':16})})
        return 条目

    def 须知要挂(自身,材料:账号菜单材料)->bool:
        '已登录、不在引导里、并且有额度须知'
        账号=材料.账号
        须知=账号.get('notice')
        return (材料.已登录 and not 账号.get('desktopOnboardingVisible')
            and not 账号.get('onboarding') and isinstance(须知,dict))

    def 子组件(自身)->tuple:
        '打开时才有菜单；提示、须知与三个对话框按各自条件出现。会听事件的子件用稳定标识，只听父级份额的带签名'
        材料=自身.读本轮()
        自身.本轮材料=材料
        自身.本轮坑名={}
        声明=[]
        if 自身.打开:
            条目=自身.菜单条目(材料.已登录)
            标识='菜单'+str((len(条目),材料.已登录,自身.忙))
            自身.本轮坑名['菜单']=标识
            声明.append((标识,菜单,{
                'open':True,
                'side':'top',
                'class':'anchor',
                'anchor':自身.触发描述(材料),
                'items':条目,
                'onClose':自身.菜单关上,
                'onSelect':自身.菜单选中,
            }))
        if 自身.登录通知>0:
            自身.本轮坑名['登录条']='登录条'
            声明.append(('登录条',吐司,{
                'text':'当前模型暂不可用，请登录后再试',
                'onDone':自身.登录条结束,
            }))
        if 自身.过期通知:
            自身.本轮坑名['过期条']='过期条'
            声明.append(('过期条',吐司,{
                'text':'登录信息已失效，请重新登录',
                'onDone':自身.过期条结束,
            }))
        if 自身.须知要挂(材料):
            自身.本轮坑名['须知']='须知'
            声明.append(('须知',账号须知卡片,{
                'notice':材料.账号.get('notice'),
                'onDismiss':自身.属性['账号操作'].赠金已关,
            }))
        if 材料.账号.get('loginVisible') and not 材料.账号.get('onboarding'):
            自身.本轮坑名['登录框']='登录框'
            声明.append(('登录框',登录对话框,{
                'account':材料.账号,
                'colorScheme':材料.色板,
                'start':自身.属性['账号操作'].开始,
                'cancel':None,#本树没有取消登录的动作，对话框据此只显示关闭
                'close':自身.关登录,
                '改用密钥':自身.改用密钥,
            }))
        if 材料.已登录 and 自身.退出影响 is not None:
            标识='退出框'+str(自身.退出影响)
            自身.本轮坑名['退出框']=标识
            声明.append((标识,登出对话框,{
                'running':自身.退出影响,
                'signOut':自身.属性['账号操作'].退出,
                'close':自身.关退出,
            }))
        return tuple(声明)

    def 渲染(自身)->元素:
        '触发按钮在菜单关闭时自己占位；打开时菜单把按钮收进自己的根'
        材料=自身.本轮材料
        根子=[]
        for 名 in ('菜单','登录条','过期条','须知','登录框','退出框'):
            坑名=自身.本轮坑名.get(名)
            if 坑名 is None:
                continue
            坑=自身.取坑(坑名)
            if 坑 is not None:
                根子.append(坑)
        if 自身.打开 is not True:
            根子.insert(0,自身.触发描述(材料))
        return div({'class':'root','data-dsh-css':样式模块},*根子)

    def 切换(自身,_事件:object=None):
        '打开或关上菜单'
        自身.打开=not 自身.打开
        自身.刷新()

    def 登录条结束(自身):
        '这条提示结束'
        自身.登录通知=0
        自身.刷新()

    def 过期条结束(自身):
        '这条提示结束'
        自身.过期通知=False
        自身.刷新()

    def 菜单关上(自身):
        '菜单自己关上时同步状态'
        if 自身.打开:
            自身.打开=False
            自身.刷新()

    def 菜单选中(自身,标识:object):
        '设置、反馈、登录或退出'
        属性=自身.属性
        if 标识=='settings':
            自身.打开=False
            属性['openSettings']()
            自身.刷新()
        elif 标识=='contact':
            自身.打开=False
            属性['账号操作'].意见反馈()
            自身.刷新()
        elif 标识=='signin':
            自身.打开=False
            开始=属性['账号操作'].开始
            if 开始 is not None:
                开始()
            自身.刷新()
        else:
            自身.请求退出()
