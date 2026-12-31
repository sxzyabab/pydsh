'''技能：一份技能是什么。

技能就是磁盘上的一个 SKILL.md：YAML 前栏写名字与描述，正文写操作步骤。
模型看到的和人在编辑器里看到的是同一个文件，没有第二份表示。

这个文件只回答一个问题：一份技能由什么组成。
技能从哪来、放在哪、谁给的、排第几，都不属于技能本身，在 技能库.py 里。
'''
from __future__ import annotations
lazy import math,os,re
lazy from dataclasses import dataclass as 数据类
lazy import yaml#只在读写技能前栏时用
lazy from .异常 import 技能定义非法

名字形态=re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*\Z',re.ASCII)
技能文件名='SKILL.md'
分界行='---'

#驼峰旧键是从 TS 照抄来的错名，出现就拒绝——写错字段名静默按默认值放行比报错难查得多
旧调用键={
    'disableModelInvocation':'disable-model-invocation',
    'modelInvocable':'disable-model-invocation',
    'userInvocable':'user-invocable',
}
真值词=frozenset(('true','yes','on'))
假值词=frozenset(('false','no','off'))


class 技能文本工具:
    '技能名判定、正文转义与 skill_content 渲染'

    @staticmethod
    def 是否技能名(名:object)->bool:
        '公开技能名是 kebab-case'
        return isinstance(名,str) and 名字形态.fullmatch(名) is not None

    @staticmethod
    def 转义文本(值:str)->str:
        '标签正文里的文本。提供方给的散文不得自己开合框架标签'
        return 值.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')

    @staticmethod
    def 渲染正文(名字:str,正文:str,提供方名:str='',资源基址:object=None)->str:
        '''规范 skill_content 块，只认渲染要用的四项。

        工具结果那条路上只有线协议字典，没有完整的 技能 对象；把渲染写成只吃这四项，
        调用方就不必为了过 技能 的字段校验而造一个描述填成技能名的假对象。
        提供方名与资源基址是这一次交付的上下文，不是技能的属性。
        '''
        if 资源基址 is None:
            提示=[
                f'此技能的资源由提供方「{技能文本工具.转义文本(提供方名)}」管理。',
                '只在需要时加载所引用的资源。',
            ]
        else:
            提示=资源基址.提示
        行=[
            f'<skill_content name="{转义属性(名字)}">',
            '<skill_resources>',
        ]
        行.extend(提示)
        行.extend([
            '</skill_resources>',
            '',
            '<skill_instructions>',
            正文,
            '</skill_instructions>',
            '</skill_content>',
        ])
        return '\n'.join(行)


def 转义属性(值:str)->str:
    '标签属性里的文本'
    return 值.replace('&','&amp;').replace('"','&quot;').replace('<','&lt;')


################################ 调用策略 ################################

@数据类(frozen=True)
class 调用策略:
    '模型面与用户面是否可调用。缺省两面都允许'
    模型可调用:bool=True
    用户可调用:bool=True

    def __post_init__(自身):
        '两面都是布尔'
        if not isinstance(自身.模型可调用,bool) or not isinstance(自身.用户可调用,bool):
            raise 技能定义非法('调用策略的两个字段必须是布尔')


################################ 资源基址 ################################

@数据类(frozen=True,kw_only=True)
class 目录基址:
    '本地目录基址。技能正文里的相对路径按它解析'
    路径:str

    @property
    def 协议(自身)->dict:
        '工具结果里的基址形状'
        return {'kind':'directory','path':自身.路径}

    @property
    def 提示(自身)->list:
        '面向模型的两行'
        return [
            f'此技能的基目录：{技能文本工具.转义文本(自身.路径)}',
            '使用此技能提到的相对路径之前，先相对基目录解析。只在需要时加载所引用的资源。',
        ]


@数据类(frozen=True,kw_only=True)
class 网址基址:
    '网址基址。相对资源按它解析'
    网址:str

    @property
    def 协议(自身)->dict:
        '工具结果里的基址形状'
        return {'kind':'url','url':自身.网址}

    @property
    def 提示(自身)->list:
        '面向模型的两行'
        return [
            f'此技能的基 URL：{技能文本工具.转义文本(自身.网址)}',
            '使用此技能提到的相对 URL 之前，先相对基 URL 解析。只在需要时加载所引用的资源。',
        ]


@数据类(frozen=True,kw_only=True)
class 不透明基址:
    '说不清位置的资源，只给一句描述'
    描述:str

    @property
    def 协议(自身)->dict:
        '工具结果里的基址形状'
        return {'kind':'opaque','description':自身.描述}

    @property
    def 提示(自身)->list:
        '面向模型的两行'
        return [
            f'此技能的资源：{技能文本工具.转义文本(自身.描述)}',
            '只在需要时加载所引用的资源。',
        ]


################################ 技能 ################################

@数据类(frozen=True,kw_only=True)
class 技能:
    '''一份技能。

    技能本身只有：叫什么、一句话说明、正文、谁能用、可选的额外路由说明。
    其余信息都不在这里——从哪个目录读出来的、谁提供的、排名多少，都是这一次查找
    的属性，不是技能的属性。所以技能可以从磁盘读、可以在内存里造、可以复制到别处，
    而不会带着一个「它原来在哪个根」的包袱。
    '''
    名字:str
    描述:str
    正文:str
    调用:调用策略=调用策略()
    何时使用:str|None=None

    def __post_init__(自身):
        '名字、描述、正文与调用策略在构造时就校验掉，因此不存在半合法的技能'
        if 技能文本工具.是否技能名(自身.名字) is False:
            raise 技能定义非法(f'技能名「{自身.名字}」不是 kebab-case')
        if not isinstance(自身.描述,str) or len(自身.描述)==0:
            raise 技能定义非法(f'技能「{自身.名字}」需要描述')
        if not isinstance(自身.正文,str):
            raise 技能定义非法(f'技能「{自身.名字}」的正文必须是字符串')
        if not isinstance(自身.调用,调用策略):
            raise 技能定义非法(f'技能「{自身.名字}」的调用策略必须是调用策略')
        if 自身.何时使用 is not None and not isinstance(自身.何时使用,str):
            raise 技能定义非法(f'技能「{自身.名字}」的何时使用必须是字符串')

    @property
    def 可给模型(自身)->bool:
        '模型目录与加载器是否包含'
        return 自身.调用.模型可调用

    @property
    def 可给用户(自身)->bool:
        '面向人的命令目录是否包含'
        return 自身.调用.用户可调用

    def 渲染(自身,提供方名:str='',资源基址:object=None)->str:
        '规范 skill_content 块。工具结果与用户显式调用共用这一段'
        return 技能文本工具.渲染正文(自身.名字,自身.正文,提供方名,资源基址)

    def 工具结果(自身,提供方名:str='',资源基址:object=None)->dict:
        'skill 工具的线协议输出。渲染回调再把它变成 skill_content'
        结果={'name':自身.名字,'provider':提供方名,'content':自身.正文}
        if 资源基址 is not None:
            结果['resourceBase']=资源基址.协议
        return 结果


################################ 磁盘上的技能 ################################

@数据类(frozen=True)
class 技能文件:
    '''磁盘上的一份 SKILL.md：它在哪，以及怎么读出来。

    路径是文件的位置，不是技能的身份。同一份技能可以从两个路径读出来，
    那时它们是两份技能，不是一份。
    '''
    路径:str

    def 读(自身)->技能:
        '''读成技能。读不了抛 OSError，前栏缺失或不合法抛 技能定义非法'''
        with open(自身.路径,encoding='utf-8') as 文件:
            文本=文件.read()
        前栏对象=前栏.拆分(文本)
        if 前栏对象 is None:
            raise 技能定义非法(f'{自身.路径} 缺少 YAML 前栏')
        return 技能(
            名字=前栏对象.名字,
            描述=前栏对象.描述,
            正文=前栏对象.正文.strip(),
            调用=前栏对象.调用,
            何时使用=前栏对象.何时使用,
        )

    def 写(自身,一份:技能):
        '写到这个路径，父目录不存在就建'
        目录=os.path.dirname(自身.路径)
        if 目录!='':
            os.makedirs(目录,exist_ok=True)
        with open(自身.路径,'w',encoding='utf-8',newline='\n') as 文件:
            文件.write(转文本(一份))

    def 删(自身):
        '删掉这个文件；它是包里的 SKILL.md 时，包目录空了就一并删掉'
        os.remove(自身.路径)
        目录=os.path.dirname(自身.路径)
        if 目录!='' and os.path.basename(自身.路径)==技能文件名:
            try:
                os.rmdir(目录)#非空说明还带着资源文件，留着
            except OSError:
                pass


def 转文本(一份:技能)->str:
    '把一份技能写成 SKILL.md 文本。只有前栏声明过的字段才写出来'
    前栏字段={'name':一份.名字,'description':一份.描述}
    if 一份.何时使用 is not None:
        前栏字段['whenToUse']=一份.何时使用
    if 一份.调用.模型可调用 is False:
        前栏字段['disable-model-invocation']=True
    if 一份.调用.用户可调用 is False:
        前栏字段['user-invocable']=False
    前栏文本=yaml.safe_dump(前栏字段,allow_unicode=True,sort_keys=False).rstrip('\n')
    return f'{分界行}\n{前栏文本}\n{分界行}\n\n{一份.正文.rstrip()}\n'


################################ 前栏 ################################

@数据类(frozen=True)
class 前栏:
    '''SKILL.md 的 YAML 前栏：字段映射与它后面的正文。

    解析只在这里做一次。取字段是属性，因此「前栏里有没有 name」这类问题
    不必每个调用方各自判断一遍。
    '''
    字段:dict
    正文:str

    @classmethod
    def 拆分(类,文本:str)->前栏|None:
        '''把一份 SKILL.md 拆成前栏与正文。

        首行与闭合行都是分界行才认；没有前栏交回 None。
        YAML 语法错、前栏不是映射、写了驼峰旧键，都抛 技能定义非法
        '''
        行列表=文本.split('\n')
        if 行列表[0].rstrip('\r')!=分界行:
            return None
        闭合=None
        for 下标 in range(1,len(行列表)):
            if 行列表[下标].rstrip('\r')==分界行:
                闭合=下标
                break
        if 闭合 is None:
            return None
        try:
            字段=yaml.safe_load('\n'.join(行列表[1:闭合]))
        except yaml.YAMLError as 错误:
            raise 技能定义非法(f'YAML 前栏非法：{错误}')
        if not isinstance(字段,dict):
            raise 技能定义非法('YAML 前栏必须是键值映射')
        for 旧键,规范键 in 旧调用键.items():
            if 旧键 in 字段:
                raise 技能定义非法(f'前栏字段「{旧键}」不受支持，请用「{规范键}」')
        return 类(字段,'\n'.join(行列表[闭合+1:]))

    def 字符串(自身,键:str)->str|None:
        '非空字符串。缺席、空串与非字符串都当没有'
        值=自身.字段.get(键)
        return 值 if isinstance(值,str) and len(值)>0 else None

    def 布尔(自身,键:str)->bool|None:
        '缺席为 None，在但不是布尔则抛错'
        if 键 not in 自身.字段:
            return None
        值=自身.字段[键]
        if isinstance(值,bool):
            return 值
        if 值==1 or 值=='1':
            return True
        if 值==0 or 值=='0':
            return False
        if isinstance(值,str) and 值.lower() in 真值词:
            return True
        if isinstance(值,str) and 值.lower() in 假值词:
            return False
        raise 技能定义非法(f'前栏字段「{键}」必须是布尔')

    @property
    def 名字(自身)->str:
        '必填。缺了说明这份文件不合法'
        值=自身.字符串('name')
        if 值 is None:
            raise 技能定义非法('前栏必须有 name')
        return 值

    @property
    def 描述(自身)->str:
        '必填。缺了说明这份文件不合法'
        值=自身.字符串('description')
        if 值 is None:
            raise 技能定义非法('前栏必须有 description')
        return 值

    @property
    def 调用(自身)->调用策略:
        '缺省两面都可调用：只有明确禁用模型调用、或明确不可供用户调用时才收紧'
        return 调用策略(
            自身.布尔('disable-model-invocation') is not True,
            自身.布尔('user-invocable') is not False,
        )

    @property
    def 何时使用(自身)->str|None:
        '可选的路由补充说明。缺席或空串都当没有'
        return 自身.字符串('whenToUse')


__all__=[
    '名字形态','技能文件名','分界行','旧调用键','真值词','假值词',
    '技能文本工具','转义属性',
    '调用策略','目录基址','网址基址','不透明基址',
    '技能','技能文件','前栏','转文本',
]
