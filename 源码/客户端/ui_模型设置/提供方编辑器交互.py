'提供方编辑器的事件块：草稿写入、提交与明文切换'
from __future__ import annotations
lazy import json
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from .模型设置规格 import 提供方编辑器规格
lazy from .存储 import 密钥引用工具,已写入,写入冲突
lazy from .模型表行 import 模型草稿

__all__=['提供方编辑器交互']


class 提供方编辑器交互:
    '一张提供方卡片的交互块。靠混入拼进 提供方编辑器，状态都在那个实例上'

    def 设字段(自身,字段名:str,下一取值:str|None):
        '纯空白清空，不把空格写进档案'
        if 自身.规格.模式 is None:
            return
        if 下一取值 is None or len(下一取值.strip())==0:
            自身.草稿=自身.规格.模式.删路径(自身.草稿,[字段名])
            return
        自身.草稿=自身.规格.模式.设路径(自身.草稿,[字段名],下一取值)

    def 改名(自身,事件:object):
        '写入显示名'
        自身.设字段('displayName',事件.target.value)
        自身.刷新()

    def 改址(自身,事件:object):
        '空串清掉地址'
        文=事件.target.value
        自身.设字段('baseURL',None if 文=='' else 文)
        自身.刷新()

    def 改协议(自身,事件:object):
        '写入协议'
        自身.设字段('api',事件.target.value)
        自身.刷新()

    def 改密钥(自身,事件:object):
        '只记密钥草稿。换内容就重新遮住，提交后才重画'
        自身.明文=None
        自身.密钥草稿=事件.target.value
        自身.刷新()

    def 切换明文(自身,明文值:str|None):
        '在这份草稿上打开或关掉明文'
        自身.明文=明文值
        自身.刷新()

    def 改模型(自身,下一模型:模型草稿):
        '整份模型数组写入草稿'
        if 自身.规格.模式 is None:
            return
        if type(下一模型) is not 模型草稿:
            raise TypeError('改模型只收模型草稿')
        自身.草稿=自身.规格.模式.设路径(
            自身.草稿,['models'],下一模型.成列表())
        自身.刷新()

    def 重置模型(自身):
        '拿掉用户层的模型数组'
        if 自身.规格.模式 is None:
            return
        自身.草稿=自身.规格.模式.删路径(自身.草稿,['models'])
        自身.刷新()

    def 列表忙变(自身,忙:object):
        '端点探询在飞'
        if 自身.规格.忙变 is not None:
            自身.规格.忙变(忙 is True)

    def 切换自定义(自身,事件:object):
        '折叠区自己管开合，不让原生 details 抢走状态'
        事件.preventDefault()
        自身.自定义开=自身.自定义开 is not True
        自身.刷新()

    def 取消(自身):
        '关闭且没有变更'
        自身.规格.关闭(False)

    def 提交到宿主(自身):
        '先写档案路径，再存密钥'
        规格=自身.规格
        if 规格.模式 is None or 规格.命名空间 is None:
            return
        if 规格.提交凭据前 is not None:
            规格.提交凭据前()
        自身.忙=True
        自身.失败=None
        if 规格.忙变 is not None:
            规格.忙变(True)
        自身.刷新()
        布局=自身.布局(规格)
        根模式=规格.模式.再水合(规格.命名空间.模式)
        节点=规格.模式.路径节点(根模式,规格.设置路径)
        失败=自身.提交一次(规格,布局,节点)
        自身.忙=False
        if 规格.忙变 is not None:
            规格.忙变(False)
        if 失败 is not None:
            自身.失败=失败
            自身.刷新()
            return
        规格.关闭(True)

    def 提交一次(自身,规格:提供方编辑器规格,布局:str,节点:object)->str|None:
        '返回失败说明。没有失败就是 None'
        模式=规格.模式
        命名空间=规格.命名空间
        路径=规格.设置路径
        回退=模式.取路径(命名空间.设置值,路径)
        密钥值=自身.密钥草稿.strip()
        档案=模式.取路径(命名空间.设置值,路径)
        点名=None
        if type(档案) is dict and 'apiKeyEnv' in 档案:
            环境变量名=档案['apiKeyEnv']
            if type(环境变量名) is str and len(环境变量名)>0:
                点名=环境变量名
        密钥引用=点名 if 点名 is not None else 密钥引用工具.推导(规格.提供方)
        #pi-ai 没点名密钥时，有草稿就把推导出的引用写进档案
        下一=自身.草稿
        if 布局=='pi-ai':
            草稿点名=自身.字符串于(自身.草稿,'apiKeyEnv')
            回退点名=自身.字符串于(回退,'apiKeyEnv')
            if 草稿点名 is None and 回退点名 is None and len(密钥值)>0:
                下一=模式.设路径(自身.草稿,['apiKeyEnv'],密钥引用)
        if 规格.仅凭据 is not True:
            错=自身.校验模型(模式.取路径(下一,['models']))
            if 错 is not None:
                return 错.说明文()
        if 规格.仅凭据 is not True and 节点 != None and len(路径)==0:
            节错=模式.校验(节点,下一)
            if 节错 is not None:
                return 节错
        #只改凭据时不动档案。原生空档写成空对象，其余按字段差量
        原生空档=False
        if 布局=='pi-ai' and 回退 is None:
            if 自身.已提交原稿 is None and len(下一)==0:
                原生空档=True
        if 规格.仅凭据 is True:
            操作表=[]
        elif 原生空档 is True:
            操作表=[{'op':'set','path':list(路径),'value':{}}]
        else:
            操作表=自身.路径操作(路径,自身.已提交原稿,下一)
        if len(操作表)>0:
            写出=规格.操作.写设置(
                命名空间.名字,操作表,自身.期望修订)
            if type(写出) is not 已写入:
                if type(写出) is 写入冲突:
                    return '这张卡片打开期间，这些设置已被其他地方改动。请关闭后重新打开，在当前值上编辑。'
                return 写出.消息
            视图=写出.视图
            用户=None
            if type(视图) is dict and 'user' in 视图:
                用户=视图['user']
            自身.已提交原稿=模式.取路径(用户,路径)
            if type(视图) is dict and 'revision' in 视图:
                自身.期望修订=视图['revision']
            自身.草稿=下一
        if len(密钥值)>0:
            存=规格.操作.存凭据(密钥引用,密钥值)
            if 存 is not None:
                return 存
        自身.密钥草稿=''
        自身.明文=None
        return None

    def 路径操作(自身,基路径:tuple,之前:object,之后:dict)->list:
        '只点名卡片看见的字段。两边都没有的字段不产生操作'
        先前={}
        if type(之前) is dict:
            先前=之前
        操作表=[]
        for 键,值 in 之后.items():
            if 键 in 先前:
                旧=json.dumps(
                    先前[键],ensure_ascii=False,separators=(',',':'))
                新=json.dumps(值,ensure_ascii=False,separators=(',',':'))
                if 旧==新:
                    continue
            操作表.append(
                {'op':'set','path':list(基路径)+[键],'value':值})
        for 键 in 先前.keys():
            if 键 not in 之后:
                操作表.append({'op':'unset','path':list(基路径)+[键]})
        return 操作表
