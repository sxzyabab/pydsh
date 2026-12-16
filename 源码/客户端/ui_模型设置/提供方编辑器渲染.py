'提供方编辑器的渲染块：标题、密钥区、自定义区与页脚'
from dataclasses import dataclass
from pywebbridge.元素 import details,div,input,option,p,select,span,summary
from .协议标注 import 协议标注
from .密钥判定 import 密钥失败
from .密钥输入 import 密钥输入
from .存储 import 协议选项
from .编辑器页脚 import 编辑器页脚,样式模块

__all__=['提供方编辑器渲染','编辑卡','密钥区','自定义区']

class 提供方编辑器渲染:
    '一张提供方卡片的渲染块。靠混入拼进 提供方编辑器，状态都在那个实例上'

    def 布局(自身,规格):
        '按命名空间决定卡片长什么样'
        if 规格.命名空间 is None:
            return 'unknown'
        if 规格.命名空间.名字=='llm-deepseek':
            return 'deepseek'
        if 规格.命名空间.名字=='llm-pi-ai':
            return 'pi-ai'
        return 'unknown'

    def 密钥错(自身,规格):
        '必填时只含空白优先于格式错误'
        if 规格.凭据必填 is True:
            if len(自身.密钥草稿)>0 and len(自身.密钥草稿.strip())==0:
                return 'keyRequired'
        return 密钥失败(自身.密钥草稿)

    def 渲染(自身):
        '整张卡。根是卡片本身，类名随仅凭据模式收窄'
        规格=自身.重读规格()
        return 编辑卡(自身,规格,自身.候选层())

    def 计算认证事实(自身,规格,布局):
        '这一轮认证引用的全部事实。密钥区与自定义区都从这里读'
        禁用=自身.禁用(规格)
        回退=自身.回退值(规格)
        拥有身份=布局=='pi-ai' and 规格.声明 is True
        基址=自身.字符串于(回退,'baseURL')
        if 基址 is None:
            基址=规格.默认基址
        端点环境=规格.基址环境
        端点注=None
        if 布局=='deepseek':
            端点注='请填写兼容 Anthropic Messages 协议的 API 地址。'
        elif 基址 is None and len(端点环境)>0:
            端点注='提供方地址配置：'+', '.join(端点环境)
        点名=自身.字符串于(回退,'apiKeyEnv')
        原生=None
        if 点名 is None and 规格.原生认证 is not None:
            原生=规格.原生认证
        认证引用=自身.认证引用(点名,原生,端点环境)
        可见=自身.认证可见(认证引用)
        提示引用=可见[0] if len(可见)>0 else None
        检查=规格.凭据检查 if 规格.凭据检查 is not None else {}
        #检测引用：第一条已配置的引用，用于说明文案
        检测引用=None
        for 引用 in 认证引用:
            信息=None
            if 引用 in 检查:
                信息=检查[引用]
            if 引用==点名 and 信息 is None:
                信息=规格.凭据
            if 信息 is not None and 信息.已配置 is True:
                检测引用=引用
                break
        检测可见=None
        if 检测引用 is not None and 检测引用 in 可见:
            检测可见=检测引用
        #全缺：每一条引用都明确未配置
        全缺=len(认证引用)>0
        for 引用 in 认证引用:
            信息=None
            if 引用 in 检查:
                信息=检查[引用]
            if 引用==点名 and 信息 is None:
                信息=规格.凭据
            if 信息 is None or 信息.已配置 is not False:
                全缺=False
                break
        #已存文件：来源是文件，留空会沿用已保存凭据
        已存文件=False
        for 引用 in 认证引用:
            信息=检查.get(引用)
            if 引用==点名 and 信息 is None:
                信息=规格.凭据
            if 信息 is not None and 信息.来源=='file':
                已存文件=True
        return 认证事实(
            禁用=禁用,回退=回退,拥有身份=拥有身份,基址=基址,
            端点环境=端点环境,端点注=端点注,点名=点名,原生=原生,
            认证引用=认证引用,可见=可见,提示引用=提示引用,
            检测引用=检测引用,检测可见=检测可见,全缺=全缺,
            已存文件=已存文件,
        )

    def 认证引用(自身,点名,原生,端点环境):
        '档案点名优先，否则用提供方自己的认证环境'
        if 点名 != None:
            return [点名]
        引用=[]
        if type(原生) is dict:
            环境=原生.get('env')
            if type(环境) is list:
                引用=list(环境)
        留下=[]
        for 项 in 引用:
            if type(项) is str and 'oauth' not in 项.lower():
                if 项 not in 端点环境:
                    留下.append(项)
        return 留下

    def 认证可见(自身,认证引用):
        '能写进提示的环境后备'
        可见=[]
        for 引用 in 认证引用:
            if type(引用) is str and 'oauth' not in 引用.lower():
                可见.append(引用)
        return 可见

    def 无密钥原生(自身,原生):
        '原生 OAuth 且没有环境后备时不画密钥框'
        if type(原生) is not dict:
            return False
        环境=原生.get('env')
        if type(环境) is not list:
            return False
        if len(环境)>0:
            return False
        OAuth=原生.get('oauth')
        return OAuth is not None and OAuth is not False

    def 密钥占位(自身,规格,提示引用,已存文件):
        '密钥框的占位说明'
        if 规格.凭据必填 is True or 提示引用 is None:
            return '输入 API 密钥'
        if 已存文件 is True:
            return '留空使用已保存凭据'
        return '留空使用环境认证（'+提示引用+'）'

    def 密钥说明(自身,可见):
        '认证说明那一句。没有环境后备时没有'
        if len(可见)==0:
            return None
        return (
            '优先使用已保存的凭据。此处显示的环境后备按以下顺序排列：'
            +' / '.join(可见)
            +'。来源依次为启动环境、$cwd/.env、$PYDSH_HOME/.env。'
        )

    def 凭据说明(自身,规格,提示引用,检测引用,全缺,已存文件):
        '没有草稿时告诉用户现在靠什么认证'
        if len(自身.密钥草稿)>0:
            return None
        if 已存文件 is True or 提示引用 is None:
            return None
        if 规格.凭据必填 is True:
            return None
        if 检测引用 is None:
            if 全缺 is True:
                return (
                    '未检测到环境变量。请填写 API 密钥，或设置环境变量 '
                    +提示引用+'。'
                )
            return '环境凭据状态尚未确认'
        return '已检测到环境变量（'+提示引用+'）'

    def 地址占位(自身,布局,基址,端点环境):
        '地址框里的占位'
        if 布局=='deepseek':
            return 'https://api.deepseek.com/anthropic（默认使用环境 DEEPSEEK_BASE_URL）'
        if 基址 is None:
            if len(端点环境)>0:
                return '由提供方配置地址'
            return '没有默认地址'
        return 基址

    def 计算页脚份额(自身,规格,布局):
        '页脚上的取消与提交。提交在飞时两个钮一起停'
        模型错=None
        if 规格.仅凭据 is not True:
            模型错=自身.校验模型(规格.模式.取路径(自身.草稿,['models']))
        不可交=自身.禁用(规格) or 布局=='unknown'
        if 不可交 is not True:
            不可交=(规格.仅凭据 is not True and 模型错 is not None)
        if 不可交 is not True:
            不可交=自身.密钥错(规格) is not None
        if 不可交 is not True:
            不可交=规格.凭据必填 is True and len(自身.密钥草稿.strip())==0
        份额={
            'busy':自身.忙,
            'submitDisabled':不可交,
            'onCancel':自身.取消,
            'onSubmit':自身.提交到宿主,
        }
        if 规格.提交标签 != None:
            份额['submitLabelKey']=规格.提交标签
        if 规格.取消标签 != None:
            份额['cancelLabelKey']=规格.取消标签
        if 规格.提交中标签 != None:
            份额['submitBusyLabelKey']=规格.提交中标签
        return 份额


@dataclass(frozen=True)
class 认证事实:
    '一轮卡片认证相关的全部只读事实'
    禁用:bool=False
    回退:object=None
    拥有身份:bool=False
    基址:object=None
    端点环境:tuple=()
    端点注:object=None
    点名:object=None
    原生:object=None
    认证引用:tuple=()
    可见:tuple=()
    提示引用:object=None
    检测引用:object=None
    检测可见:object=None
    全缺:bool=False
    已存文件:bool=False


class 编辑卡(div):
    '一张提供方卡片的整个描述树。标题、密钥、自定义区、错误行与页脚'
    def __init__(自身,页面,规格,候选):
        类名='editor'
        if 规格.仅凭据 is True:
            类名='addBlock'
        子=[]
        节点=None
        if 规格.模式 is not None and 规格.命名空间 is not None:
            根模式=规格.模式.再水合(规格.命名空间.模式)
            节点=规格.模式.路径节点(根模式,规格.设置路径)
        if 节点 == None:
            #设置路径解析不出来：整张卡只剩一句错误
            子.append(p(
                {'class':'error','data-dsh-css':样式模块},
                str(规格.提供方)+': '+'无法解析设置路径',
            ))
        else:
            if 规格.隐藏标题 is not True:
                头子=[span(
                    {'class':'editorTitle','data-dsh-css':样式模块},
                    规格.显示名 if 规格.显示名 != None else '')]
                if 规格.提供方!=规格.显示名:
                    头子.append(span(
                        {'class':'editorRoute','data-dsh-css':样式模块},
                        str(规格.提供方)))
                子.append(div(
                    {'class':'editorHeader','data-dsh-css':样式模块},*头子))
            布局=页面.布局(规格)
            if 布局=='unknown':
                #认不出的命名空间不画密钥区，只提示去配置文件里改
                子.append(p(
                    {'class':'advancedHint','data-dsh-css':样式模块},
                    '其余字段在 cordis.patch.yml 中，请直接编辑对应段。'
                    +' ('+str(规格.命名空间.名字)+')',
                ))
            else:
                事实=页面.计算认证事实(规格,布局)
                子.append(密钥区(页面,规格,事实))
                if 规格.仅凭据 is not True:
                    子.append(自定义区(页面,规格,布局,事实))
            if 页面.失败 is not None:
                子.append(p({'class':'error','data-dsh-css':样式模块},
                    页面.失败))
            if 规格.仅凭据 is not True:
                模型错=页面.校验模型(规格.模式.取路径(页面.草稿,['models']))
                if 模型错 is not None:
                    子.append(p(
                        {'class':'advancedHint','data-dsh-css':样式模块},
                        '模型 '+str(模型错['index']+1)+': '+模型错['key'],
                    ))
            子.append(编辑器页脚(页面.计算页脚份额(规格,布局)))
        if 候选 is not None:
            子.append(候选)
        super().__init__({'class':类名,'data-dsh-css':样式模块},*子)


class 密钥区(div):
    '密钥标签、输入框、认证说明与错误'
    def __init__(自身,页面,规格,事实):
        行子=[span({'class':'fieldLabel','data-dsh-css':样式模块},'API 密钥')]
        行子.append(密钥输入({
            'value':页面.密钥草稿,
            'placeholder':页面.密钥占位(规格,事实.提示引用,事实.已存文件),
            'aria-label':'API 密钥',
            'aria-invalid':页面.密钥错(规格) is not None,
            'required':规格.凭据必填,
            'autoFocus':规格.自动聚焦凭据,
            'disabled':事实.禁用,
            'onChange':页面.改密钥,
        },页面.明文,页面.切换明文))
        凭据注=页面.凭据说明(
            规格,事实.提示引用,事实.检测引用,事实.全缺,事实.已存文件)
        if 凭据注 is not None:
            注类='advancedHint'
            if 事实.全缺 is True:
                注类='notice'
            elif 事实.检测引用 is not None:
                注类='savedNotice'
            行子.append(p(
                {'class':注类,'data-dsh-css':样式模块,
                 'id':str(规格.提供方)+'-credential-hint'},
                凭据注,
            ))
        错=页面.密钥错(规格)
        if 错 is not None:
            错文='该 API 密钥格式错误，请检查。'
            if 错=='keyRequired':
                错文='请输入 API 密钥后继续。'
            elif 错=='keyBlank':
                错文='请输入 API 密钥；留空则保持已存储的密钥。'
            行子.append(p({'class':'error','data-dsh-css':样式模块},错文))
        说明=页面.密钥说明(事实.可见)
        if 说明 is not None:
            行子.append(p({'class':'advancedHint','data-dsh-css':样式模块},
                说明))
        super().__init__({'class':'field','data-dsh-css':样式模块},*行子)


class 自定义区(details):
    '折叠的自定义区：显示名、地址、协议与模型目录'
    def __init__(自身,页面,规格,布局,事实):
        体子=[]
        拥有身份=事实.拥有身份
        if 拥有身份 is True:
            现名=页面.字符串于(页面.草稿,'displayName')
            下层=规格.模式.取路径(规格.命名空间.基础,规格.设置路径)
            占=页面.字符串于(下层,'displayName')
            名框={
                'class':'input',
                'data-dsh-css':样式模块,
                'type':'text',
                'value':现名 if 现名 != None else '',
                'placeholder':占 if 占 != None else str(规格.提供方),
            'aria-label':'显示名称',
            #占位用基础层的显示名，没有就用提供方标识
            '已变更时':页面.改名,
            }
            if 事实.禁用 is True:
                名框['disabled']=True
            体子.append(div(
                {'class':'field','data-dsh-css':样式模块},
                span({'class':'fieldLabel','data-dsh-css':样式模块},
                    '显示名称'),
                input(名框),
            ))
        现址=页面.字符串于(页面.草稿,'baseURL')
        址框={
            'class':'input',
            'data-dsh-css':样式模块,
            'type':'text',
            'value':现址 if 现址 != None else '',
            'placeholder':页面.地址占位(布局,事实.基址,事实.端点环境),
            'aria-label':'API 地址',
            '已变更时':页面.改址,
        }
        if 事实.端点注 != None:
            址框['aria-describedby']=str(规格.提供方)+'-endpoint-hint'
        if 事实.禁用 is True:
            址框['disabled']=True
        址行子=[
            span({'class':'fieldLabel','data-dsh-css':样式模块},'API 地址'),
            input(址框),
        ]
        if 事实.端点注 != None:
            址行子.append(span(
                {'class':'advancedHint','data-dsh-css':样式模块,
                 'id':str(规格.提供方)+'-endpoint-hint'},
                事实.端点注,
            ))
        体子.append(div(
            {'class':'field','data-dsh-css':样式模块},*址行子))
        探询协议=页面.字符串于(页面.草稿,'api')
        if 探询协议 is None:
            探询协议=页面.字符串于(事实.回退,'api')
        if 拥有身份 is True:
            项列=[]
            if 探询协议 is None:
                项列.append(option({'value':''},'未选择'))
            for 候选 in 协议选项(规格.命名空间,规格.模式):
                项列.append(option({'value':候选},协议标注(候选)))
            选属性={
                'class':'input selectInput',
                'data-dsh-css':样式模块,
                'value':探询协议 if 探询协议 != None else '',
                'aria-label':'API 协议',
                '已变更时':页面.改协议,
            }
            if 事实.禁用 is True:
                选属性['disabled']=True
            体子.append(div(
                {'class':'field','data-dsh-css':样式模块},
                span({'class':'fieldLabel','data-dsh-css':样式模块},
                    'API 协议'),
                select(选属性,*项列),
            ))
        目录=页面.目录描述(规格,布局)
        if 目录 != None:
            体子.append(目录)
        自定义属性={'class':'customized','data-dsh-css':样式模块}
        if 页面.自定义开 is True:
            自定义属性['open']=True
        super().__init__(
            自定义属性,
            summary(
                {'class':'customizedSummary','data-dsh-css':样式模块,
                 '被点击时':页面.切换自定义},
                '自定义设置',
            ),
            div({'class':'customizedBody','data-dsh-css':样式模块},
                *体子),
        )
