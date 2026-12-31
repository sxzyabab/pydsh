'''命令界面的数据契约：业务包交来的命令登记、弹选项、搜索文案与消费令牌。

业务包按上游的线协议形状用 dict 交进来，在本包入口一次解析成这些对象；
只有回交给业务包的回调与事件才重新生成 dict。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ...工具.值 import 解析数据类,字段

__all__=[
    '选定确认','选定选项组','选定选项','弹出搜索文字','弹出选定规格','动作规格',
    '命令界面规格','命令贡献','命令装饰','菜单片段','键入片段',
]


@解析数据类(错误=TypeError)
class 选定确认:
    '一行选项在选中前必须先确认的风险门文案'
    标题:str=字段(键名='title')
    说明:str=字段(键名='description')
    勾选文案:str=字段(键名='acknowledgeLabel')
    取消文案:str=字段(键名='cancelLabel')
    确认文案:str=字段(键名='confirmLabel')


@解析数据类(错误=TypeError)
class 选定选项组:
    '调用方给的组名与显示标题。同名共享一个分组节'
    名:str=字段(键名='name')
    标签:str=字段(键名='label')


@解析数据类(错误=TypeError)
class 选定选项:
    '弹出一行。可选字段缺席时是 None，转字典时也不补键'
    标识:str=字段(键名='id')
    标签:str=字段(键名='label')
    徽标:str|None=字段(键名='badge',默认值=None)
    说明:str|None=字段(键名='detail',默认值=None)
    分组:选定选项组|None=字段(键名='group',默认值=None)
    已选中:bool=字段(键名='active',默认值=False)
    确认:选定确认|None=字段(键名='confirmation',默认值=None)

    def 命中(自身,查询:str)->bool:
        '标签或说明里含查询词。查询已小写'
        if 查询 in 自身.标签.lower():
            return True
        if 自身.说明 is None:
            return False
        return 查询 in 自身.说明.lower()


@解析数据类(错误=TypeError)
class 弹出搜索文字:
    '命令自带的搜索框文案。没给搜索文字时外壳用通用文案'
    占位:str=字段(键名='placeholder')
    空目录:str=字段(键名='empty')
    无结果:str=字段(键名='noResults')


@数据类(frozen=True)
class 弹出选定规格:
    'popupSelect 命令的界面：选项回调、选中回调与搜索文案'
    选项:object
    选定:object
    搜索文字:object|None=None
    搜索模式:str='substring'

    @classmethod
    def 从原始(类,名:str,原始:dict)->弹出选定规格:
        '校验 popupSelect 规格。options 与 onSelect 必须是函数'
        if not callable(原始.get('options')):
            raise TypeError('命令 "'+名+'" 的 ui.options 必须是函数')
        if not callable(原始.get('onSelect')):
            raise TypeError('命令 "'+名+'" 的 ui.onSelect 必须是函数')
        取文字=原始['searchLabels'] if 'searchLabels' in 原始 else None
        if 取文字 is not None and not callable(取文字):
            raise TypeError('命令 "'+名+'" 的 ui.searchLabels 必须是函数')
        模式=原始['searchMode'] if 'searchMode' in 原始 else None
        return 类(
            选项=原始['options'],
            选定=原始['onSelect'],
            搜索文字=取文字,
            搜索模式='substring' if 模式 is None else 模式,
        )

    def 取搜索文字(自身)->弹出搜索文字|None:
        '打开时问一次搜索文案。没给就 None'
        if 自身.搜索文字 is None:
            return None
        return 弹出搜索文字.解析(自身.搜索文字())


@数据类(frozen=True)
class 动作规格:
    'action 命令的界面：裸调用时跑一个客户端回调'
    执行:object

    @classmethod
    def 从原始(类,名:str,原始:dict)->动作规格:
        '校验动作规格。run 必须是函数'
        if not callable(原始.get('run')):
            raise TypeError('命令 "'+名+'" 的 ui.run 必须是函数')
        return 类(执行=原始['run'])


class 命令界面规格:
    '命令的界面规格：弹出选定或动作两种，按 kind 分出变体'
    @staticmethod
    def 从原始(名:str,原始:object)->弹出选定规格|动作规格:
        '校验并分出变体。kind 不认识就抛出'
        if not isinstance(原始,dict):
            raise TypeError('命令 "'+名+'" 的 ui 必须是对象')
        种类=原始['kind'] if 'kind' in 原始 else None
        if 种类=='popupSelect':
            return 弹出选定规格.从原始(名,原始)
        if 种类=='action':
            return 动作规格.从原始(名,原始)
        raise TypeError('命令 "'+名+'" 的 ui.kind "'+str(种类)+'" 不认识')


@数据类(frozen=True)
class 命令贡献:
    '一条客户端命令：菜单行文案与界面。菜单行每次候选都现读回调'
    名:str
    可用:object
    界面:object
    标签:object|None=None
    说明:object|None=None
    图标:object|None=None

    @classmethod
    def 从原始(类,原始:object)->命令贡献:
        '校验一条客户端命令登记。名字、可用判定与界面必填'
        if not isinstance(原始,dict):
            raise TypeError('命令登记必须是对象')
        名=原始['name'] if 'name' in 原始 else None
        if not isinstance(名,str) or 名=='':
            raise TypeError('命令登记的名字必须是非空字符串')
        if not callable(原始.get('available')):
            raise TypeError('命令 "'+名+'" 的 available 必须是函数')
        for 键名 in ('label','description'):
            值=原始[键名] if 键名 in 原始 else None
            if 值 is not None and not callable(值):
                raise TypeError('命令 "'+名+'" 的 '+键名+' 必须是函数')
        return 类(
            名=名,
            可用=原始['available'],
            界面=命令界面规格.从原始(名,原始['ui'] if 'ui' in 原始 else None),
            标签=原始['label'] if 'label' in 原始 else None,
            说明=原始['description'] if 'description' in 原始 else None,
            图标=原始['icon'] if 'icon' in 原始 else None,
        )


@数据类(frozen=True)
class 命令装饰:
    '挂在一条宿主命令上的裸调用界面。不是第二条命令，只换裸调用'
    名:str
    可用:object
    界面:object

    @classmethod
    def 从原始(类,原始:object)->命令装饰:
        '校验一条装饰登记。名字、可用判定与界面必填'
        if not isinstance(原始,dict):
            raise TypeError('命令装饰必须是对象')
        名=原始['name'] if 'name' in 原始 else None
        if not isinstance(名,str) or 名=='':
            raise TypeError('命令装饰的名字必须是非空字符串')
        if not callable(原始.get('available')):
            raise TypeError('命令 "'+名+'" 的 available 必须是函数')
        return 类(
            名=名,
            可用=原始['available'],
            界面=命令界面规格.从原始(名,原始['ui'] if 'ui' in 原始 else None),
        )


@数据类(frozen=True)
class 菜单片段:
    '菜单点选交出的令牌：输入触发给的词跨度'
    跨度:dict

    def 守卫(自身)->dict:
        '消费这个令牌用的守卫载荷'
        return {'kind':'span','span':自身.跨度}


@数据类(frozen=True)
class 键入片段:
    '回车交出的令牌：草稿里那一个裸令牌'
    令牌:str

    def 守卫(自身)->dict:
        '消费这个令牌用的守卫载荷'
        return {'kind':'bare-token','token':自身.令牌}
