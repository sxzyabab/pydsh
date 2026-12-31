'所有者这一会话的分享对话框'
from __future__ import annotations
lazy from pywebbridge.元素 import button,div,footer,h2,header,img,input,p,span
lazy from ....客户端.ui_基础界面组件 import 按钮
lazy from ....客户端.ui_基础界面组件 import 模态
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ....客户端.样式工具 import 剪贴板工具
lazy from ..分享选项 import 分享选项工具
lazy from ..所有者分享 import 所有者分享工具
lazy from ..所有者.所有者身份 import 可以创建分享
lazy from ..所有者.分享中继地址 import 分享中继地址
lazy from ..所有者.所有者身份登录 import 所有者身份登录
lazy from .分享编辑状态 import 分享编辑状态
lazy from .ui_分享编辑面板 import 分享编辑面板
lazy from .ui_分享创建表单 import 分享创建状态,分享创建表单
lazy from .样式_分享对话框 import 样式模块,所有样式

__all__=['分享对话框']


class 错误行(div):
    '对话框里的一行动手错误'
    def __init__(自身,文本:str):
        '红色文字，读屏会念'
        super().__init__({'class':'error','data-dsh-css':样式模块,'role':'alert'},文本)


class 分享对话框(组件):
    '先定地址和登录，再创建或编辑这一会话的分享'
    __样式表__=所有样式
    需要页面能力=True

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只存份额和子状态，不建节点'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.链接=''
        自身.错误=''
        自身.已复制=False
        自身.已关=False
        自身.已启=False
        译函数=自身.属性.get('t')
        自身.中继=分享中继地址({
            'shares':自身.属性.get('shares'),
            'sessionId':自身.属性.get('sessionId'),
            'defaultRelay':自身.属性.get('defaultRelay') or '',
            't':译函数,'变更':自身.通知,
        })
        自身.身份=所有者身份登录({
            'window':自身.属性.get('window'),
            'shares':自身.属性.get('shares'),
            'relay':自身.中继.有效中继,
            't':译函数,'onVerified':自身.登录完成,'变更':自身.通知,
        })
        自身.编辑=分享编辑状态({
            'shares':自身.属性.get('shares'),
            'sessionId':自身.属性.get('sessionId'),
            'onLink':自身.采纳链接,'t':译函数,'变更':自身.通知,
        })
        自身.创建状态=分享创建状态(自身.创建选项)
        自身.创建状态.变更=自身.通知

    def 子组件(自身)->tuple:
        '创建表单、编辑面板与模态都由渲染器安放。链接为空时只有创建表单'
        译函数=自身.属性.get('t')
        声明=[]
        if 自身.链接=='':
            声明.append(('创建表单',分享创建表单,{
                'form':自身.创建状态,
                'disabled':自身.可以配置() is not True,'t':译函数,
            }))
        else:
            声明.append(('编辑面板',分享编辑面板,{
                'visible':True,'edit':自身.编辑,'t':译函数,
            }))
        面板=自身.造面板(译函数)
        声明.append(('模态',模态,{
            'open':True,'headless':True,'onClose':自身.请求关闭,
            'title':分享选项工具.获取文案(译函数,'dialog.title'),'class':'modal','children':面板,
        }))
        return tuple(声明)

    def 渲染(自身)->object:
        '整页只有一层模态坑'
        自身.启动()
        自身.同步对话框()
        模态坑=自身.取坑('模态')
        if 模态坑 is None:
            return span({'style':'display:contents'})
        return span({'style':'display:contents'},模态坑)

    def 启动(自身):
        '首次渲染后启动读取，再测一次权限'
        if 自身.已启 is True:
            return
        自身.已启=True
        自身.中继.启动()
        自身.身份.启动()
        自身.编辑.启动()
        自身.也许测权限()

    def 通知(自身):
        '状态变了就刷新'
        if 自身.已关 or 自身.根 is None:
            return
        自身.刷新()

    def 创建选项(自身)->dict:
        '创建那一刻的检查和身份'
        return {
            'shares':自身.属性.get('shares'),
            'sessionId':自身.属性.get('sessionId'),
            'sessionTitle':自身.属性.get('sessionTitle') or '',
            'connectivity':自身.中继.连通,
            'permission':自身.中继.权限,
            'ownerIdentity':自身.身份.状态,
            'offered':自身.编辑.提供,
            'testConnectivity':自身.中继.测试连通,
            'testPermission':自身.中继.测试权限,
            'onError':自身.设错误,
            'onCreated':自身.采纳创建,
            'identityStateLine':自身.身份.状态行,
            't':自身.属性.get('t'),
        }

    def 登录完成(自身):
        '新凭据不算旧地址的再验证，权限也要重问'
        自身.中继.设置需再验证(False)
        自身.中继.重置权限()

    def 采纳链接(自身,链接:object):
        '还没有链接时采用列表里的那条'
        if 自身.链接=='' and isinstance(链接,str) and 链接!='':
            自身.链接=链接
            自身.通知()

    def 采纳创建(自身,数据:object,信息:object):
        '先摆上链接，再按宿主记录填编辑区'
        自身.链接=所有者分享工具.字段(数据,'link') or ''
        报出=None if not isinstance(信息,dict) else 信息.get('reportedMode')
        分叉=False if not isinstance(信息,dict) else 信息.get('allowsFork')
        自身.编辑.采纳创建(数据,报出,分叉)

    def 设错误(自身,消息:object):
        '创建失败的那一行'
        自身.错误=消息 or ''
        自身.通知()

    def 直接关闭(自身):
        '取消不警告未保存，但要停掉这一页的读取'
        自身.关闭()

    def 关闭(自身):
        '关掉对话框并把关闭交给业主'
        关闭回调=自身.属性.get('onClose')
        自身.拆除()
        if callable(关闭回调):
            关闭回调()

    def 拆除(自身):
        '停掉读取和登录'
        自身.已关=True
        自身.中继.停止()
        自身.身份.停止()
        自身.编辑.停止()
        super().拆除()

    def 请求关闭(自身):
        '有没保存的选择时先警告一次'
        if 自身.创建状态.正在创建中():
            return
        if 自身.编辑.脏() and 自身.编辑.已警告丢弃 is not True:
            自身.编辑.警告丢弃()
            return
        自身.关闭()

    def 保存中继(自身,地址:str):
        '带着当前身份去存地址'
        自身.中继.保存(地址,{
            'verified':自身.身份.状态.get('state')=='verified',
            'refresh':自身.身份.刷新,
        })

    def 复制(自身):
        '复制分享链接'
        已写入=剪贴板工具.写剪贴板(自身.链接) is True
        自身.已复制=已写入
        if 已写入:
            自身.错误=''
        else:
            自身.错误=分享选项工具.获取文案(自身.属性.get('t'),'dialog.copyFailed')
        自身.通知()

    def 可以配置(自身)->bool:
        '只有已登录才能配分享'
        return 可以创建分享(自身.身份.状态)

    def 活动登录(自身)->dict|None:
        '地址还没生效时，登录阶段不盖过地址那一行'
        登录=自身.身份.登录
        if 登录 is None or 登录.get('phase')=='verified':
            return None
        if 自身.中继.已命名 is not True or 自身.中继.草稿未保存():
            return None
        return 登录

    def 状态行(自身)->object:
        '先地址，再连通，再登录，再账号，再发布权限'
        译函数=自身.属性.get('t')
        尝试=自身.活动登录()
        if 尝试 is not None:
            return 自身.身份.阶段行(尝试.get('phase'),尝试.get('failure'))
        if 自身.中继.草稿未保存():
            return 分享选项工具.获取文案(译函数,'dialog.relayUnsavedHint')
        if 自身.中继.已命名 is not True:
            return 分享选项工具.获取文案(译函数,'dialog.addressHint')
        if 自身.中继.需再验证:
            return 分享选项工具.获取文案(译函数,'dialog.relayReverify')
        if 自身.中继.连通=='unreachable':
            return 自身.中继.连通错误
        if 自身.中继.连通!='ok':#testing 与未定都在检查
            return 分享选项工具.获取文案(译函数,'dialog.connectivityChecking')
        if 自身.可以配置() is not True:
            return 自身.身份.状态行()
        if 自身.中继.权限=='checking':
            return 分享选项工具.获取文案(译函数,'dialog.permissionChecking')
        if 自身.中继.权限=='blocked' or 自身.中继.权限=='warn':
            return 自身.中继.权限错误
        if 自身.中继.权限=='ok':
            return 分享选项工具.获取文案(译函数,'dialog.permissionOk')
        return 分享选项工具.获取文案(译函数,'dialog.permissionPending')

    def 状态类(自身)->str:
        '成功、警告，或必须处理的失败'
        尝试=自身.活动登录()
        if 尝试 is not None:
            return 'testWarn' if 尝试.get('phase')=='failed' else 'description'
        if 自身.中继.已命名 is not True or 自身.中继.草稿未保存() or 自身.中继.需再验证:
            return 'testWarn' if 自身.中继.需再验证 else 'description'
        if 自身.中继.连通=='unreachable':
            return 'testFail'
        if 自身.中继.连通!='ok':
            return 'description'
        if 自身.可以配置() is not True:
            return 'testWarn'
        if 自身.中继.权限=='blocked':
            return 'testFail'
        if 自身.中继.权限=='warn':
            return 'testWarn'
        if 自身.中继.权限=='ok':
            return 'testOk'
        return 'description'

    def 状态是警报(自身)->bool:
        '只有失败的登录才用 alert'
        尝试=自身.活动登录()
        return 尝试 is not None and 尝试.get('phase')=='failed'

    def 创建受阻(自身)->object:
        '创建按钮不能点时，用挡住它的那句话当提示'
        译函数=自身.属性.get('t')
        if 自身.中继.已命名 is not True or 自身.中继.草稿未保存():
            return 分享选项工具.获取文案(译函数,'dialog.addressHint')
        if 自身.中继.连通=='unreachable':
            return 自身.中继.连通错误
        if 自身.可以配置() is not True:
            return 自身.身份.状态行()
        if 自身.中继.权限=='blocked':
            return 自身.中继.权限错误
        return None

    def 可以验证(自身)->bool:
        '地址已保存而且答得上，才能登录'
        return 自身.中继.已命名 is True and 自身.中继.草稿未保存() is not True and 自身.中继.连通=='ok'

    def 也许测权限(自身):
        '连通而且已登录之后，自己问一次能不能发布'
        if 自身.中继.连通!='ok':
            return
        if 自身.身份.状态.get('state')!='verified':
            return
        if 自身.中继.权限!='idle':
            return
        自身.中继.测试权限()

    def 同步对话框(自身):
        '先按状态重铺子件，再把译函数交给三个服务对象'
        if 自身.已关:
            return
        译函数=自身.属性.get('t')
        if 自身.身份.中继!=自身.中继.有效中继:
            自身.身份.换地址(自身.中继.有效中继)
        自身.中继.译函数=译函数
        自身.身份.译函数=译函数
        自身.编辑.译函数=译函数

    def 造面板(自身,译函数:object)->object:
        '无头模态里放地址、账号、权限和页脚'
        #页头放标题、帮助、管理和关闭
        属性=自身.属性
        会话标题=属性.get('sessionTitle') or ''
        标题文=分享选项工具.获取文案(译函数,'dialog.title')
        帮助文=分享选项工具.获取文案(译函数,'dialog.help')
        关文=分享选项工具.获取文案(译函数,'dialog.cancel' if 自身.链接=='' else 'dialog.done')
        页头子=[
            div({'class':'panelTitleBlock','data-dsh-css':样式模块},
                h2({'class':'panelTitle','data-dsh-css':样式模块},标题文),
                span({
                    'class':'sessionTitle','data-dsh-css':样式模块,'title':会话标题,
                },会话标题),
            ),
            button({
                'type':'button','class':'iconAction','data-dsh-css':样式模块,
                'aria-label':帮助文,'title':帮助文,
            },'?'),
            span({'class':'headerGap','data-dsh-css':样式模块}),
        ]
        管理=属性.get('onManage')
        if callable(管理):
            管理属性={'type':'button','class':'textAction','data-dsh-css':样式模块}
            if 自身.创建状态.忙碌:
                管理属性['disabled']=True
            管理属性['被点击时']=自身.点击_管理按钮
            页头子.append(button(管理属性,分享选项工具.获取文案(译函数,'dialog.manage')))
        页头子.append(button({
            'type':'button','class':'iconAction','data-dsh-css':样式模块,
            'aria-label':关文,'被点击时':自身.点击_关闭按钮,
        },'×'))

        #中继地址。没保存的草稿留一行提示
        中继文=分享选项工具.获取文案(译函数,'dialog.relay')
        输入属性={
            'class':'relayInput','data-dsh-css':样式模块,
            'aria-label':中继文,
            'placeholder':分享选项工具.获取文案(译函数,'dialog.relayUnset'),
            'value':自身.中继.草稿,
            'title':自身.中继.草稿,
            '输入中时':自身.改地址,
            '失焦时':自身.失焦,
            '键按下时':自身.按键输入,
        }
        if 自身.中继.忙碌:
            输入属性['disabled']=True
        输入框=input(输入属性)
        未存样式={}
        if 自身.中继.草稿未保存() is not True:
            未存样式['display']='none'#不占位
        未存=span({
            'class':'hint','data-dsh-css':样式模块,'data-dsh-relay-unsaved':'',
        },分享选项工具.获取文案(译函数,'dialog.relayUnsavedHint'),样式=未存样式)
        地址子=[
            span({'class':'label','data-dsh-css':样式模块},中继文),
            div({'class':'linkRow','data-dsh-css':样式模块},输入框),
            未存,
        ]
        if 自身.中继.错误!='':
            地址子.append(span({
                'class':'testFail','data-dsh-css':样式模块,'role':'alert',
            },自身.中继.错误))
        正文子=[div({'class':'field','data-dsh-css':样式模块},*地址子)]

        #已有分享链接时给出只读框
        if 自身.链接!='':
            链文=分享选项工具.获取文案(译函数,'dialog.shareLink')
            链框属性={
                'class':'relayInput','data-dsh-css':样式模块,'aria-label':链文,
                'value':自身.链接,'readonly':True,
                '聚焦时':自身.选中链,
            }
            复制钮=按钮(
                变体='outline',
                按下=自身.复制,
                子节点=分享选项工具.获取文案(译函数,'dialog.copied' if 自身.已复制 else 'dialog.copy'))
            正文子.append(div({'class':'field','data-dsh-css':样式模块},
                span({'class':'label','data-dsh-css':样式模块},链文),
                div({'class':'linkRow','data-dsh-css':样式模块},input(链框属性),复制钮),
                span({'class':'hint','data-dsh-css':样式模块},分享选项工具.获取文案(译函数,'dialog.linkHelp')),
            ))

        #已核身显示头像和名称，否则给出登录
        账号子=[]
        if 自身.身份.状态.get('state')=='verified':
            头像=自身.身份.状态.get('avatarUrl')
            if isinstance(头像,str):
                账号子.append(img({
                    'class':'identityAvatar','data-dsh-css':样式模块,
                    'src':头像,'alt':'',
                }))
            提示=自身.身份.提示()
            名称属性={'class':'identityName','data-dsh-css':样式模块}
            if 提示 is not None:#到期提示
                名称属性['title']=提示
            名字=自身.身份.名称()
            名字文='' if 名字 == None else str(名字)
            账号子.append(span(名称属性,名字文))
            账号子.append(span({'class':'headerGap','data-dsh-css':样式模块}))
            再登属性={'type':'button','class':'textAction','data-dsh-css':样式模块}
            if 自身.创建状态.忙碌 or 自身.身份.忙碌() or 自身.可以验证() is not True:
                再登属性['disabled']=True
            if 自身.可以验证() is not True:
                再登属性['title']=分享选项工具.获取文案(译函数,'dialog.identity.verifyBlocked')
            再登属性['被点击时']=自身.点击_再登录按钮
            账号子.append(button(再登属性,分享选项工具.获取文案(译函数,'dialog.identity.reverify')))
        elif 自身.身份.需要验证():
            账号子.append(按钮(
                变体='primary',
                尺寸='sm',
                禁用=自身.创建状态.忙碌 or 自身.身份.忙碌() or 自身.可以验证() is not True,
                按下=自身.身份.开始,
                子节点=分享选项工具.获取文案(译函数,'dialog.identity.verify')))
        elif 自身.身份.状态.get('state')=='unknown':
            账号子.append(按钮(
                变体='ghost',
                尺寸='sm',
                禁用=自身.创建状态.忙碌 or 自身.可以验证() is not True,
                按下=自身.身份.刷新,
                子节点=分享选项工具.获取文案(译函数,'dialog.identity.retry')))
        正文子.append(div({'class':'accountRow','data-dsh-css':样式模块},*账号子))

        #状态行、表单坑和创建错误
        正文子.append(span({
            'class':自身.状态类(),'data-dsh-css':样式模块,
            'role':'alert' if 自身.状态是警报() else 'status',
        },自身.状态行()))
        表单坑=自身.取坑('创建表单')
        if 表单坑 is not None:
            正文子.append(表单坑)
        编辑坑=自身.取坑('编辑面板')
        if 编辑坑 is not None:
            正文子.append(编辑坑)
        if 自身.创建状态.模式结果=='notGranted':
            正文子.append(p({
                'class':'testWarn','data-dsh-css':样式模块,
            },分享选项工具.获取文案(译函数,'dialog.sessionMode.notGranted')))
        if 自身.错误!='':
            正文子.append(错误行(自身.错误))

        #没有链接时创建，有链接时保存权限
        页脚子=[]
        if 自身.链接=='':
            页脚子.append(按钮(
                变体='outline',
                禁用=自身.创建状态.忙碌,
                按下=自身.直接关闭,
                子节点=分享选项工具.获取文案(译函数,'dialog.cancel')))
            受阻=自身.创建受阻()
            创建钮=按钮(
                变体='primary',
                禁用=自身.创建状态.忙碌 or 自身.中继.检测中 or 自身.中继.已命名 is not True or 自身.中继.草稿未保存() or 自身.中继.连通=='unreachable' or 自身.中继.权限=='blocked' or 可以创建分享(自身.身份.状态) is not True,
                按下=自身.创建状态.创建,
                子节点=分享选项工具.获取文案(译函数,'dialog.creating' if 自身.创建状态.忙碌 else ('dialog.testing' if 自身.中继.检测中 else 'dialog.create')),
                额外属性=None if 受阻 is None else {'title':受阻})
            页脚子.append(创建钮)
        else:
            if 自身.编辑.脏():
                脏类='testWarn' if 自身.编辑.已警告丢弃 else 'hint'
                脏键='dialog.permissions.discard' if 自身.编辑.已警告丢弃 else 'dialog.permissions.unsaved'
                页脚子.append(span({'class':脏类,'data-dsh-css':样式模块},分享选项工具.获取文案(译函数,脏键)))
            页脚子.append(span({'class':'headerGap','data-dsh-css':样式模块}))
            页脚子.append(按钮(
                变体='outline',
                按下=自身.请求关闭,
                子节点=分享选项工具.获取文案(译函数,'dialog.done')))
            页脚子.append(按钮(
                变体='primary',
                禁用=自身.编辑.脏() is not True or 自身.编辑.保存中 or 自身.编辑.可编辑分享 is None,
                按下=自身.编辑.保存权限,
                子节点=分享选项工具.获取文案(译函数,'dialog.permissions.saving' if 自身.编辑.保存中 else 'dialog.permissions.save')))
        return div({'class':'panel','data-dsh-css':样式模块},
            header({'class':'panelHeader','data-dsh-css':样式模块},*页头子),
            div({'class':'body','data-dsh-css':样式模块},*正文子),
            footer({'class':'panelFooter','data-dsh-css':样式模块},*页脚子),
        )

    def 点击_管理按钮(自身,事件:object=None):
        '打开全部分享'
        管理=自身.属性.get('onManage')
        if callable(管理):
            管理()

    def 点击_关闭按钮(自身,事件:object=None):
        '走关闭，未保存会先警告'
        自身.请求关闭()

    def 点击_再登录按钮(自身,事件:object=None):
        '再走一次登录'
        自身.身份.开始()

    def 选中链(自身,事件:object=None):
        '聚焦时选中整条链接'
        目标=getattr(事件,'target',None)
        if 目标 is not None and hasattr(目标,'select'):
            目标.select()

    def 输入值(自身,事件:object)->str:
        '输入框当前的内容'
        目标=getattr(事件,'target',None)
        if 目标 is None:
            return ''
        值=getattr(目标,'value','')
        return '' if 值 == None else str(值)

    def 改地址(自身,事件:object=None):
        '改草稿就刷新，未保存提示跟着这一轮重算'
        自身.中继.编辑草稿(自身.输入值(事件),False)

    def 失焦(自身,事件:object=None):
        '离开输入框时，没保存的地址写回去'
        值=自身.输入值(事件)
        if 值.strip()!='' and (自身.中继.已命名 is not True or 自身.中继.草稿未保存()):
            自身.保存中继(值)

    def 按键输入(自身,事件:object=None):
        '回车保存地址'
        if getattr(事件,'key',None)!='Enter':
            return
        if hasattr(事件,'preventDefault'):
            事件.preventDefault()
        自身.保存中继(自身.输入值(事件))
