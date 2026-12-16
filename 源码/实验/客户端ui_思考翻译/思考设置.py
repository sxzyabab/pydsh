'插件页上的翻译服务、目标语言和对外发送说明'
from pywebbridge.元素 import div,label,option,p,select
from ...客户端.ui_基础界面组件 import (
    按钮,
    标签,
    按钮所有样式 as 按钮样式表,
    标签所有样式 as 标签样式表,
)
from ...客户端.ui_基础界面组件 import 取值字段
from ...客户端.ui_基础界面组件 import 组件
from ...客户端.ui_基础界面组件 import 设置表单外壳,设置表单样式表 as 设置表单样式
from .偏好表单 import 设置表单变了,翻译偏好变了
from .样式_思考翻译 import 样式模块,所有样式 as 思考样式

__all__=['思考设置']


class 提示段(p):
    '设置页里的一条说明'
    def __init__(自身,文本):
        '只有文字不同'
        super().__init__({'class':'notice','data-dsh-css':样式模块},文本)


def 服务名(提供方):
    '提供方在选项里的中文'
    if 提供方=='bing':
        return 'Bing'
    if 提供方=='google':
        return 'Google'
    if 提供方=='deepseek-account':
        return 'DeepSeek Flash · 账号（付费）'
    if 提供方=='deepseek-official':
        return 'DeepSeek Flash · 官方 API（付费）'
    return 提供方#不认识的原样显示


class 思考设置(组件):
    '暂存的翻译偏好，并写明哪些文本会离开宿主'
    __样式表__=(*思考样式,*标签样式表,*按钮样式表,*设置表单样式)#槽位只挂本页声明的样式表，共享原语的样式要在这里带上
    必需份额=('view','翻译表单','翻译偏好',
        'edit','resetField','discard','save')
    __监听事件__=(设置表单变了,翻译偏好变了)

    def __init__(自身,属性):
        '记下第一轮草稿与可用路由'
        super().__init__(属性)
        自身.状态=自身.属性['翻译表单'].读()
        自身.可用提供方=自身.属性['翻译偏好'].读可用()

    def 同步表单(自身):
        '每次提交前重读草稿与可用路由'
        自身.状态=自身.属性['翻译表单'].读()
        自身.可用提供方=自身.属性['翻译偏好'].读可用()

    def 子组件(自身):
        '目标语言交给共享取值字段，草稿与复位接回表单动作'
        状态=自身.属性['翻译表单'].读()
        if 状态['available'] is not True:
            return ()
        语言=状态['targetLanguage']

        def 编辑语言(文本):
            '草稿留在共享表单，保存时一起写入'
            自身.属性['edit']('targetLanguage',文本)

        def 复位语言():
            '恢复宿主默认值，交回此刻该显示的文本'
            return 自身.属性['resetField']('targetLanguage')

        return (('目标语言',取值字段,{
            '标识':'cot-translation-target-language',
            '标题':'目标语言',
            '文本':语言['text'],
            '已覆盖':语言['overridden'],
            '非法':语言['invalid'],
            '禁用':状态['writable'] is not True or 状态['saving'] is True,
            '提示':'auto 使用界面语言；也可填写语言代码，例如 zh、en、ja',
            '非法说明':'请填写 auto 或语言代码，例如 zh、en、ja',
            '编辑回调':编辑语言,
            '复位回调':复位语言,
        }),)

    def 渲染(自身):
        '对外发送说明、服务下拉与目标语言字段'
        #同步之后才知道草稿、可用路由和禁用
        自身.同步表单()
        状态=自身.状态
        可用=自身.可用提供方
        草稿=状态['provider']
        已选=草稿['text']
        缺服务=已选!='' and 已选 not in 可用
        禁用=状态['writable'] is not True or 状态['saving'] is True

        def 换服务(事件=None):
            '记下这次选择，再按宿主刷新可用路由'
            自身.属性['edit']('provider',事件.target.value)
            自身.属性['refreshProviders']()

        def 复位服务():
            '服务草稿恢复为宿主默认值'
            自身.属性['resetField']('provider')

        #已覆盖时标题带复位；不在可用列表里的当前值仍留在下拉
        标题子=[label({'htmlFor':'cot-translation-provider'},'翻译服务')]
        if 草稿['overridden']:
            标题子.append(标签(语气='neutral',子='已覆盖'))
            标题子.append(按钮('恢复默认',尺寸='sm',禁用=禁用,按下=复位服务))
        选项列=[]
        if 缺服务:
            选项列.append(option({'value':已选,'disabled':True,'selected':True},
                服务名(已选)+' — 不可用'))
        for 提供方 in 可用:
            项属性={'value':提供方}
            if 提供方==已选:
                项属性['selected']=True
            选项列.append(option(项属性,服务名(提供方)))
        选属性={'id':'cot-translation-provider','已变更时':换服务}
        if 禁用:
            选属性['disabled']=True
        if 草稿['invalid']:
            选属性['aria-invalid']='true'
        服务子=[
            div({'class':'toolbar','data-dsh-css':样式模块},*标题子),
            select(选属性,*选项列),
        ]
        #草稿非法或服务不可用时，在下拉下面写状态
        if 草稿['invalid']:
            服务子.append(p({'role':'status','data-dsh-css':样式模块},'请选择翻译服务'))
        elif 缺服务:
            服务子.append(p({
                'class':'notice',
                'data-dsh-css':样式模块,
                'role':'status',
            },'此服务暂不可用，请配置 DeepSeek 账号或官方 API 服务，或选择可用的翻译服务'))
        #付费服务改用付费提示，再接目标语言
        付费=已选 in ('deepseek-account','deepseek-official')
        控子=[
            提示段(
                '展开的思考内容会发送给所选翻译服务，可能包含私有代码或对话细节。'),
            提示段(
                '每个未缓存片段都会通过所选账号或官方 API 凭据单独发送一次付费的 DeepSeek Flash 请求；'
                '重新展开会复用已保存的译文，更改服务、语言、原文或请求设置可能发送新的付费请求'
                if 付费
                else 'Bing 和 Google 翻译无需额外登录或 API key，但匿名接口可能拒绝或限制请求'),
            div({'class':'field','data-dsh-css':样式模块},*服务子),
        ]
        语言坑=自身.取坑('目标语言')
        if 语言坑 != None:
            控子.append(语言坑)
        return 设置表单外壳(状态,控子,自身.属性['discard'],自身.属性['save'])
