'账号授权对话框。失败后可以取消当前尝试再重试'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,h2,p,span,元素
lazy from ..ui_基础界面组件 import (
    模态规格,模态样式模块 as 模态模块,模态样式表,
)
lazy from ..ui_基础界面组件 import 描边图标集
lazy from ..ui_基础界面组件 import 组件
lazy from ..样式工具 import 剪贴板工具
lazy from ...工具.线程调度 import 线程调度器#复制定时走进程内定时堆
lazy from .登记环境 import 账号变了
lazy from .授权网址 import 授权网址工具
lazy from .样式_登录对话框 import 样式模块,所有样式 as 登录款式

__all__=['登录对话框','登录对话框规格','所有样式']

所有样式=[*模态样式表,*登录款式]

进行中阶段=('initializing','waiting-browser','exchanging','committing')


@数据类(frozen=True)
class 登录对话框规格:
    '''登录框这一轮的只读形状。
    account 缺席或不是 dict 时没有视图，按未登录处理；
    view.status 为 credential-stored 才算已登录；
    attempt.phase 缺席按 None；阶段在进行中或本地忙都算活动；
    account.loginFailed、account.failed 或阶段 failed 都算出错；
    阶段 failed 且 errorCode 为 no-response 时失败键是 noResponse，
    其余失败键是 failed；
    阶段 expired 算过期，committing 算提交中；
    colorScheme 只认 light 与 dark，其余按 light；
    start、close、改用密钥 缺席或不可调用时没有对应动作；
    attempt 的编号或授权地址换了就算换过一次尝试。
    '''
    已登录:bool=False
    活动:bool=False
    等待:bool=False
    出错:bool=False
    过期:bool=False
    提交中:bool=False
    失败键:str='failed'
    授权:object=None
    视图在:bool=False
    色板:str='light'
    复制结果:object=None
    尝试键:object=None
    开始:object=None
    关闭:object=None
    用密钥:object=None


class 登录对话框(组件):
    '等待浏览器、超时、失败和复制登录链接'
    __样式表__=所有样式
    __监听事件__=(账号变了,)#父级只换份额；尝试阶段一变这一层自己刷

    def __init__(自身,属性:dict):
        '记下对话框自己的忙、失败与复制结果'
        super().__init__(属性)
        自身.忙=False
        自身.失败了=False
        自身.复制记录=None#(尝试键, 结果) 二元组，换一次尝试就自然失效
        自身.复制定时=None

    def 读规格(自身)->登录对话框规格:
        '这一轮的只读形状。外部份额只在这里读一次，渲染只读字段'
        属性=自身.属性
        忙=自身.忙
        失败了=自身.失败了
        复制记录=自身.复制记录
        账号=属性['account'] if 'account' in 属性 else None
        if type(账号) is not dict:
            账号={}
        视图=账号['view'] if 'view' in 账号 else None
        if type(视图) is not dict:
            视图=None
        尝试=视图.get('attempt') if 视图 is not None else None
        if type(尝试) is not dict:
            尝试=None
        阶段=尝试.get('phase') if 尝试 is not None else None
        已登录=视图 is not None and 视图.get('status')=='credential-stored'
        活动=忙 or 阶段 in 进行中阶段
        过期=阶段=='expired'
        提交中=阶段=='committing'
        账号失败=bool(账号.get('loginFailed')) or bool(账号.get('failed'))
        #宿主没回时失败键是 noResponse。复制结果只对得上这一次尝试才留
        出错=账号失败 or 阶段=='failed'
        失败键='failed'
        if (not 账号失败 and not 失败了 and 阶段=='failed'
                and 尝试 is not None and 尝试.get('errorCode')=='no-response'):
            失败键='noResponse'
        授权=尝试['authorizeUrl'] if 尝试 is not None and 'authorizeUrl' in 尝试 else None
        尝试键=None
        if 尝试 is not None:
            尝试键=(
                尝试['id'] if 'id' in 尝试 else None,
                授权,
            )
        色板='light'
        候选=属性['colorScheme'] if 'colorScheme' in 属性 else None
        if 候选 in ('light','dark'):
            色板=候选
        开始=属性['start'] if 'start' in 属性 else None
        if 开始 == None or not callable(开始):
            开始=None
        关闭=属性['close'] if 'close' in 属性 else None
        if 关闭 == None or not callable(关闭):
            关闭=None
        用密钥=属性['改用密钥'] if '改用密钥' in 属性 else None
        if 用密钥 == None or not callable(用密钥):
            用密钥=None
        复制结果=None
        if 复制记录 is not None and 复制记录[0]==尝试键:
            复制结果=复制记录[1]
        return 登录对话框规格(
            已登录=已登录,
            活动=活动,
            等待=活动 and not 出错,
            出错=出错,
            过期=过期,
            提交中=提交中,
            失败键=失败键,
            授权=授权,
            视图在=视图 is not None,
            色板=色板,
            复制结果=复制结果,
            尝试键=尝试键,
            开始=开始,
            关闭=关闭,
            用密钥=用密钥,
        )

    def 渲染(自身)->元素:
        '遮罩与对话框。已登录时交一个不占布局的空壳'
        规格=自身.读规格()
        if 规格.已登录:
            return span({'style':'display:contents'})
        框规格=模态规格.从份额({
            'open':True,
            'headless':True,
            'title':'',
            'class':'dialog',
            'onClose':自身.点击_关闭按钮,
        })
        return div({'class':'root','data-dsh-css':模态模块},
            *框规格.拼对话框(自身.点击_关闭按钮,
                [自身.内容描述(规格),自身.动作描述(规格)]))

    def 内容描述(自身,规格:登录对话框规格)->元素:
        '标题、说明与关闭钮'
        关钮=button({
            'data-dsh-css':样式模块,
            'class':'close',
            'type':'button',
            'aria-label':'关闭',
            '被点击时':自身.点击_关闭按钮,
        },描边图标集.关闭描边({'size':14}))
        return div({'data-dsh-css':样式模块,'class':'content'},
            div({'data-dsh-css':样式模块,'class':'header'},
                h2({'data-dsh-css':样式模块,'class':'title'},自身.标题文(规格)),
                关钮,
            ),
            p({'data-dsh-css':样式模块,'class':'description'},
                *自身.说明描述(规格)),
        )

    def 标题文(自身,规格:登录对话框规格)->str:
        '按阶段选标题'
        if 规格.出错:
            return '登录失败'
        if 规格.活动:
            return '等待登录'
        if 规格.过期:
            return '登录已超时'
        return '开始使用'

    def 说明描述(自身,规格:登录对话框规格)->tuple:
        '等待时可复制链接，其余按失败、过期或初次使用给一句'
        if 规格.等待:
            复制文='复制登录链接'
            if 规格.复制结果=='copiedLink':
                复制文='链接已复制'
            elif 规格.复制结果=='copyFailed':
                复制文='复制失败'
            链属性={
                'data-dsh-css':样式模块,
                'class':'link',
                'type':'button',
                '被点击时':自身.点击_复制按钮,
            }
            if 规格.授权 == None or 规格.授权=='':
                链属性['disabled']=True#属性值为假仍会禁用，所以只在需要时写上
            return (
                span({},'没有自动打开新页面？'),
                button(链属性,复制文),
                span({},'，手动打开登录页完成登录。'),
            )
        if 规格.出错:
            if 规格.失败键=='noResponse':
                失败文='操作未完成，可能是网络异常，请检查你的网络状况后重试'
            else:
                失败文='操作未完成，请重试。'
            return (span({},失败文),)
        if 规格.过期:
            return (span({},'请重新登录后继续操作。'),)
        return (span({},'登录 DeepSeek 账号，或添加 API Key，即可开始使用。你的项目和文件保存在本地。'),)

    def 动作描述(自身,规格:登录对话框规格)->元素:
        '次按钮与主按钮。等待时主按钮里是转圈'
        if 规格.等待:
            主子=[描边图标集.加载描边({
                'class':'spinner',
                'data-dsh-css':样式模块,
                'size':16,
            })]
        elif 规格.过期 or 规格.出错:
            主子=['重新登录']
        else:
            主子=['登录']
        次文='关闭' if 规格.活动 else '添加 API Key'
        次钮=button({
            'type':'button',
            'data-dsh-css':样式模块,
            'class':'secondaryButton',
            'disabled':规格.提交中 or 自身.忙,
            '被点击时':自身.点击_次要按钮,
        },次文)
        主属性={
            'type':'button',
            'data-dsh-css':样式模块,
            'class':'primaryButton',
            'disabled':(自身.忙 or 规格.提交中 or 规格.等待
                or not 规格.视图在),
            '被点击时':自身.点击_主要按钮,
        }
        if 规格.等待:
            主属性['aria-label']='请在浏览器中继续'
        return div({'data-dsh-css':样式模块,'class':'actions'},
            次钮,
            button(主属性,*主子),
        )

    def 点击_关闭按钮(自身,_事件:object=None):
        '提交中不能关'
        规格=自身.读规格()
        if 规格.提交中 or 自身.忙:
            return
        if 规格.关闭 is not None:
            规格.关闭()

    def 点击_次要按钮(自身,_事件:object=None):
        '进行中则关闭，否则去添加密钥'
        规格=自身.读规格()
        if 规格.活动:
            自身.点击_关闭按钮()
            return
        if 规格.用密钥 is not None:
            规格.用密钥()

    def 点击_主要按钮(自身,_事件:object=None):
        '主按钮执行重试或发起'
        def 重试():
            '重新发起'
            规格=自身.读规格()
            if 规格.开始 is not None:
                规格.开始()
        自身.执行(重试)

    def 点击_复制按钮(自身,_事件:object=None):
        '把带主题的授权链接放进剪贴板'
        规格=自身.读规格()
        授权=规格.授权
        if 授权 == None or 授权=='':
            return
        网址=授权网址工具.授权网址带主题(授权,规格.色板)
        if 剪贴板工具.写剪贴板(网址):
            自身.复制记录=(规格.尝试键,'copiedLink')
        else:
            自身.复制记录=(规格.尝试键,'copyFailed')
        自身.清复制()

        def 收起():
            '两秒后回到复制登录链接'
            自身.复制定时=None
            自身.复制记录=None
            自身.刷新()

        自身.复制定时=线程调度器.排期(2000,收起)
        自身.刷新()

    def 清复制(自身):
        '撤掉还没到点的复制结果'
        定时=自身.复制定时
        if 定时 is not None:
            自身.复制定时=None
            定时()

    def 执行(自身,动作:可调用):
        '动作失败时留在对话框里，允许再试'
        自身.忙=True
        自身.失败了=False
        自身.刷新()
        try:
            动作()
        except Exception:
            自身.失败了=True
        finally:
            自身.忙=False
            自身.刷新()

    def 拆除(自身):
        '卸下复制计时'
        自身.清复制()
        super().拆除()
