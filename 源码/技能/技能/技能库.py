'''技能库：技能放在哪，以及怎么按名字取。

技能本身在 技能.py。这个文件回答另一个问题：一组技能怎么组织、怎么找。
两种形态：一个目录里的技能（技能库），和几条写死的技能（固定技能库）。

注册表要的「来源」不在这里——来源是注册表怎么记账，见 __init__.py。
'''
from __future__ import annotations
lazy import os
lazy from collections.abc import Callable as 可调用,Iterator as 迭代器,Mapping
lazy from dataclasses import dataclass as 数据类
lazy from .技能 import 技能,技能文件,技能文件名,技能文本工具

平铺后缀='.md'
系统目录名='.system'#用户根下这个子目录里的东西不作为技能出现

#技能根的来源标签。这几个值会写进注册表的记账里，也出现在忽略同名技能时的日志
来源项目dsh='project-dsh'
来源项目agents='project-agents'
来源自定义='custom'
来源用户dsh='user-dsh'
来源用户agents='user-agents'
来源随包='bundled'

#排名决定同一个名字出现在多个根里时谁胜。小的先胜
项目dsh排名=100
项目agents排名=200
自定义排名=300
用户dsh排名=400
用户agents排名=500
捆绑排名=600#随包技能排最后，用户自带的总能盖过它


################################ 一个目录 ################################

@数据类(frozen=True)
class 位置:
    '一份技能在磁盘上的入口文件，以及它的资源目录（平铺形式没有）'
    名字:str
    路径:str
    目录:str|None

    def 文件(自身)->技能文件:
        '这个位置的入口文件'
        return 技能文件(自身.路径)


class 技能库(Mapping):
    '''一个目录里的技能，按名字取。

    两种布局都认：`<名字>/SKILL.md` 是包，`<名字>.md` 是平铺。每次访问都读磁盘，
    因此编辑器里改完立刻就能读到新内容，不需要谁去刷新缓存。
    '''
    def __init__(自身,根目录:str):
        '根目录不存在时库是空的，不报错——技能根按需出现是常态'
        自身.根目录=os.path.abspath(根目录)

    def __repr__(自身)->str:
        '调试用的一行摘要，只报目录'
        return f'技能库({自身.根目录!r})'

    def __iter__(自身)->迭代器:
        '目录里有哪些技能名，按磁盘上的名字排序'
        return iter([位置项.名字 for 位置项 in 自身.位置表])

    def __len__(自身)->int:
        '目录里有几份技能'
        return len(自身.位置表)

    def __getitem__(自身,名字:str)->技能:
        '''读一份技能。这个名字在磁盘上不存在才抛 KeyError。

        文件在但读不了或定义不合法抛原错误：把「写坏了」说成「不存在」会让坏文件
        无声消失，调用方也就无从知道该修哪一份。
        '''
        位置项=自身.定位(名字)
        if 位置项 is None:
            raise KeyError(名字)
        return 位置项.文件().读()

    def __setitem__(自身,名字:str,一份:技能):
        '把一份技能写进库里，写成包形式 `<名字>/SKILL.md`。已存在就覆盖'
        if 一份.名字!=名字:
            raise ValueError(f'键「{名字}」与技能名「{一份.名字}」不一致')
        技能文件(os.path.join(自身.根目录,名字,技能文件名)).写(一份)

    def __delitem__(自身,名字:str):
        '删掉一份技能；包目录空了就一并删掉'
        位置项=自身.定位(名字)
        if 位置项 is None:
            raise KeyError(名字)
        位置项.文件().删()

    @property
    def 位置表(自身)->list:
        '目录里的全部技能位置，按名字排序。每次访问都是一次 scandir'
        try:
            条目列表=sorted(os.scandir(自身.根目录),key=lambda 条目:条目.name)
        except OSError:
            return []
        结果=[]
        for 条目 in 条目列表:
            if 条目.name==系统目录名:
                continue
            if 条目.is_dir():
                名字=条目.name
                路径=os.path.join(条目.path,技能文件名)
                if 技能文本工具.是否技能名(名字) is False or os.path.isfile(路径) is False:
                    continue#不是合法技能名的目录、或没有入口文件的目录都不算技能
                结果.append(位置(名字,路径,条目.path))
            elif 条目.is_file() and 条目.name.endswith(平铺后缀):
                名字=条目.name[:-len(平铺后缀)]
                if 技能文本工具.是否技能名(名字) is False:
                    continue
                结果.append(位置(名字,条目.path,None))
        return 结果

    def 定位(自身,名字:str)->位置|None:
        '一个名字在磁盘上的位置。包形式优先，其次平铺形式'
        if 技能文本工具.是否技能名(名字) is False:
            return None
        包路径=os.path.join(自身.根目录,名字,技能文件名)
        if os.path.isfile(包路径):
            return 位置(名字,包路径,os.path.join(自身.根目录,名字))
        平铺路径=os.path.join(自身.根目录,名字+平铺后缀)
        if os.path.isfile(平铺路径):
            return 位置(名字,平铺路径,None)
        return None


################################ 一组目录 ################################

@数据类(frozen=True)
class 技能根:
    '''一个待扫描的技能目录。

    来源与排名是「这个根在注册表里算什么」，不是目录本身的属性，因此跟着根走，
    不跟着技能走。
    '''
    路径:str
    来源:str
    排名:int|float
    项目根:str|None=None
    跳过系统:bool=False

    def 建库(自身)->技能库:
        '把根包成技能库'
        return 技能库(自身.路径)


def 标准根(工作目录:str|None,主目录:str,智能体家目录:str,自定义目录:list,随包目录:str|None)->list:
    '''本机默认的技能根，按优先级从高到低。

    项目根是含 .git 的最近祖先；找不到就用工作目录本身。
    '''
    根列表=[]
    if 工作目录 is not None:
        项目根=找项目根(os.path.abspath(工作目录))
        根列表.append(技能根(os.path.join(项目根,'.pydsh','skills'),来源项目dsh,项目dsh排名,项目根=项目根))
        根列表.append(技能根(os.path.join(项目根,'.agents','skills'),来源项目agents,项目agents排名,项目根=项目根))
    for 路径 in 自定义目录:
        根列表.append(技能根(os.path.abspath(路径),来源自定义,自定义排名))
    根列表.append(技能根(os.path.join(主目录,'skills'),来源用户dsh,用户dsh排名,跳过系统=True))
    根列表.append(技能根(os.path.join(智能体家目录,'skills'),来源用户agents,用户agents排名))
    if 随包目录 is not None:
        根列表.append(技能根(os.path.abspath(随包目录),来源随包,捆绑排名))
    return 根列表


def 找项目根(工作目录:str)->str:
    '向上找含 .git 的目录；一路到文件系统根都没有就退回工作目录'
    当前=工作目录
    while True:
        if os.path.exists(os.path.join(当前,'.git')):
            return 当前
        父路径=os.path.dirname(当前)
        if 父路径==当前:
            return 工作目录
        当前=父路径


################################ 注册表要的：一个来源 ################################

class 技能来源:
    '''一组技能根，同时是注册表要的来源。

    本机多个根（项目、自定义、用户、随包）在这里合成一个来源：逐根扫描，
    排名小的先到先得，因此同一个名字出现在多个根里时排名高的胜出。
    根表是每次现算的，因为根对工作目录敏感。

    扫描前要顺手做点事（比如把根表交给监视器）的调用方，传一个 扫描前 回调，
    不必为此继承。
    '''
    def __init__(自身,根列表:可调用,提供方名:str,扫描前:可调用|None=None):
        '根列表 是 (工作目录) -> 根表；扫描前 是 (根表) -> None'
        自身.根列表=根列表
        自身.提供方名=提供方名
        自身.扫描前=扫描前

    def 记录表(自身,工作目录:str|None,记警告:可调用)->dict:
        '''逐根扫描，交回 名字 → (技能, 根, 路径)。

        排名小的先到先得，所以同一个名字只有排名最高的那个根贡献它。
        读不了的那一份记一笔跳过，不拖垮其余：上层要的是「现在能用哪些」，
        但坏文件必须留痕，否则它和「目录里没有这份技能」无法区分。
        '''
        根表=自身.根列表(工作目录)
        if 自身.扫描前 is not None:
            自身.扫描前(根表)
        结果={}
        for 根 in sorted(根表,key=lambda 项:项.排名):
            库=根.建库()
            for 位置项 in 库.位置表:
                if 位置项.名字 in 结果:
                    continue#排名更小的根已经贡献了这个名字
                try:
                    结果[位置项.名字]=(位置项.文件().读(),根,位置项.路径)
                except (OSError,ValueError) as 错误:
                    记警告(f'技能「{位置项.名字}」已跳过：{错误}')
        return 结果


class 固定来源:
    '''几条名字写死的技能，同时是注册表要的来源。

    随包技能都是这个形状。条目表是 名字 → (读取函数, 根)。
    '''
    def __init__(自身,条目表:dict,提供方名:str):
        '条目表决定有几条、叫什么、怎么读'
        自身.条目表=条目表
        自身.提供方名=提供方名

    def 记录表(自身,工作目录:str|None,记警告:可调用)->dict:
        '全部读一遍，交回 名字 → (技能, 根, 路径)。读不了的记一笔跳过'
        结果={}
        for 名字,(读取,根) in 自身.条目表.items():
            try:
                结果[名字]=(读取(名字),根,根.路径)
            except (OSError,ValueError) as 错误:
                记警告(f'技能「{名字}」已跳过：{错误}')
        return 结果


__all__=[
    '平铺后缀','系统目录名',
    '来源项目dsh','来源项目agents','来源自定义','来源用户dsh','来源用户agents','来源随包',
    '项目dsh排名','项目agents排名','自定义排名','用户dsh排名','用户agents排名','捆绑排名',
    '位置','技能库','技能根','标准根','找项目根','技能来源','固定来源',
]
