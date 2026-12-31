'''设置提供方负责登记、解析和串行写入，子类负责加载文档和持久化用户节。解析叠层是模式缺省，再叠基线，再叠用户节。'''
from __future__ import annotations
lazy import copy
lazy import math
lazy import re
lazy import pydantic#pydantic 模型类在设置页与配置投影里各认一次
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from threading import RLock as 可重入锁类#同一线程里的观察者回写不能把自己锁死
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from ...依赖.cordis import 纤程状态
lazy from . import (
    异常,
    标记,
    脱敏,
    数据架构,
)
lazy from .异常 import 设置错误,设置冲突错误
lazy from .标记 import 密钥,易变
lazy from .脱敏 import 脱敏密钥,脱敏工具
lazy from .数据架构 import 转成朴素配置,提取易变表单,投影表单,是否易变路径
if 仅类型检查:
    from ...依赖.cordis import 上下文,纤程

__all__=[
    '设置提供方','设置命名空间工具','json工具','设置段工具',
    '命名空间变化事件','命名空间描述','设置段钩子','页面策略',
    '脱敏密钥','转成朴素配置','提取易变表单','投影表单','是否易变路径',
    '密钥','易变','标记',
    '设置错误','设置冲突错误',
]

命名空间形态='^[a-z][a-z0-9-]*$'
命名空间模式=re.compile(命名空间形态)
命名空间变化事件='settings/namespaces-changed'#登记或摘掉命名空间时发，载荷是命名空间名
纤程已拆除=纤程状态.已拆除
纤程卸载中=纤程状态.卸载中
_未写=sentinel('_未写')#可选键没写时的标记，成字典时不带这个键

@数据类
class 命名空间登记:
    '一个已登记命名空间的运行时记账'
    命名空间:str
    模式:object
    基线:object
    生效:object
    校验:object
    解析值:object
    修订:int
    观察者列表:list
    拥有纤程:object

@数据类
class 设置观察者:
    '一个已挂上的解析值观察者。摘掉时只把活跃标成假'
    回调:object
    活跃:bool

@数据类(frozen=True)
class 页面策略:
    '某纤程的自动页面策略。自动生成缺席时按真'
    自动生成:bool|None=None

@数据类(frozen=True)
class 命名空间描述:
    'describe 的一条。离开本包时按原键组回'
    命名空间:str
    自动生成:bool
    模式:object
    当前值:object
    修订:int
    生效:object
    基线:object=None
    用户:object=None
    密钥:object=None

    def 转字典(自身)->dict:
        '设置控制器按 ns、value、revision、base、user、secrets 读'
        结果={
            'ns':自身.命名空间,
            'autoGenerate':自身.自动生成,
            'schema':自身.模式,
            'value':自身.当前值,
            'revision':自身.修订,
            'applies':自身.生效,}
        if 自身.基线 is not None:
            结果['base']=自身.基线
        if 自身.用户 is not None:
            结果['user']=自身.用户
        if 自身.密钥 is not None:
            结果['secrets']=[一项.转字典() for 一项 in 自身.密钥]
        return 结果

class 设置命名空间工具:
    '校验并交出设置命名空间短名'

    @staticmethod
    def 设置命名空间(短名:str)->str:
        '设置命名空间必须是小写短名，和插件短名同一套'
        if not isinstance(短名,str) or 命名空间模式.fullmatch(短名) is None:
            raise 设置错误(f'设置命名空间 "{短名}" 必须是小写字母开头，后面只含小写字母、数字或连字符')
        return 短名


class json工具:
    'JSON 对象与深等'

    @staticmethod
    def json深度相等(左份:object,右份:object)->bool:
        'JSON 数据的深等。标量还要比类型，所以 1 和 1.0 不相等'
        if 左份 is 右份:
            return True
        if 左份==右份 and type(左份) is type(右份) and not isinstance(左份,(dict,list)):
            return True
        if isinstance(左份,list) or isinstance(右份,list):
            if not isinstance(左份,list) or not isinstance(右份,list) or len(左份)!=len(右份):
                return False
            for 左项,右项 in zip(左份,右份):
                if not json工具.json深度相等(左项,右项):
                    return False
            return True
        if not isinstance(左份,dict) or not isinstance(右份,dict) or len(左份)!=len(右份):
            return False
        for 字段键 in 左份:
            if 字段键 not in 右份 or not json工具.json深度相等(左份[字段键],右份[字段键]):
                return False
        return True

    @staticmethod
    def 是否普通对象(输入值:object)->bool:
        '纯 dict。列表、子类实例和 None 都不是'
        return type(输入值) is dict

    @staticmethod
    def 合并对象(下层:dict,上层:dict)->dict:
        '两边都是普通对象时逐键合并。数组和其他值整段换成上层'
        合并=dict(下层)
        for 字段键,上层值 in 上层.items():
            下层值=合并[字段键] if 字段键 in 合并 else None
            if 字段键 in 合并 and json工具.是否普通对象(下层值) and json工具.是否普通对象(上层值):
                合并[字段键]=json工具.合并对象(下层值,上层值)
            else:
                合并[字段键]=上层值
        return 合并


class 纤程工具:
    '读消费方纤程是否正在拆除'

    @staticmethod
    def 是否卸载中(上下文:上下文)->bool:
        '消费方自己的纤程正在拆，或已经拆完'
        状态=上下文.纤程.状态
        return 状态==纤程卸载中 or 状态==纤程已拆除


class 设置作用域:
    '一个已登记命名空间的所有者句柄'
    def __init__(自身,提供方:设置提供方,命名空间:str,登记:命名空间登记):
        '记下提供方、名字和登记记录'
        自身._提供方=提供方
        自身._命名空间=命名空间
        自身._登记=登记

    def 获取解析值(自身)->object:
        '当前解析值：模式缺省，然后基线，然后用户层'
        return 自身._登记.解析值

    def 观察解析值(自身,回调:可调用)->可调用:
        '观察已提交的解析值。返回摘掉自己的函数'
        观察者=设置观察者(回调,True)
        自身._登记.观察者列表.append(观察者)

        def 拆除():
            观察者.活跃=False
            监听列表=自身._登记.观察者列表
            if 观察者 in 监听列表:
                监听列表.remove(观察者)

        return 拆除

    def 合并用户节(自身,补丁:object):
        '把补丁合并进用户层'
        return 自身._提供方.合并用户节(自身._命名空间,补丁)

    def 替换用户节(自身,段落:object):
        '整节换成这份用户节'
        return 自身._提供方.替换用户节(自身._命名空间,段落)

class 设置提供方(服务):
    '设置服务。子类提供加载文档和持久化用户节。基类负责登记、解析和串行写入'
    def __init__(自身,上下文:上下文,配置:object|None=None):
        '登记为 settings。配置不参与，写入不由配置开关'
        super().__init__(上下文,'settings')
        自身._登记表={}
        自身._文档={}
        自身._呈现表={}#纤程到自动页面策略
        自身._写锁=可重入锁类()
        自身._已停=False
        自身.__dict__[服务.初始化]=自身._初始化

    def 登记页面策略(自身,策略:页面策略,拥有者:纤程|None=None)->可调用:
        '登记调用方实例的自动页面策略，返回摘掉它的拆除器'
        纤程=拥有者 if 拥有者 is not None else 自身.所属上下文.纤程
        先前=自身._呈现表[纤程] if 纤程 in 自身._呈现表 else None
        写入=策略
        自身._呈现表[纤程]=写入

        def 拆除():
            '只拆自己写进去的那一份'
            if 纤程 in 自身._呈现表 and 自身._呈现表[纤程] is 写入:
                if 先前 is None:
                    自身._呈现表.pop(纤程,None)
                else:
                    自身._呈现表[纤程]=先前
        return 拆除

    def 是否已停(自身)->bool:
        '拆除之后不再接受新的写入'
        return 自身._已停

    def _初始化(自身):
        '先加载并发布文档。拆除时拒绝新写入，并等到已排队的写和观察者结束'
        def 拆除():
            自身._已停=True
        yield 拆除
        自身.发布文档(自身.加载文档())

    @property
    def 可写(自身)->bool:
        '进程内能不能把合并用户节落到存储'
        raise NotImplementedError('设置提供方必须实现可写')

    @property
    def 文档路径(自身):
        '用户可编辑文档的路径。不是文件时为空'
        return None

    def 准备文档(自身):
        '给外部编辑器准备文档，默认就是文档路径'
        return 自身.文档路径

    def 加载文档(自身)->dict:
        '读出命名空间到原始节的文档'
        raise NotImplementedError('设置提供方必须实现加载文档')

    def 持久化用户节(自身,命名空间:str,段落:dict):
        '把一个命名空间的用户节写入存储'
        raise NotImplementedError('设置提供方必须实现持久化用户节')

    def 登记命名空间(自身,命名空间:str,模式对象:object,选项:dict|None=None)->设置作用域:
        '登记模式并返回作用域。模式是 pydantic 模型类；登记挂在调用方纤程上，纤程拆除就摘掉'
        if 命名空间 in 自身._登记表:
            raise 设置错误(f'设置命名空间 "{命名空间}" 已经登记')
        if 选项 is None:
            选项={}
        基线=选项['base'] if 'base' in 选项 else None
        生效=选项['applies'] if 'applies' in 选项 else None
        if 生效 is None:
            生效='live'
        校验=选项['validate'] if 'validate' in 选项 else None
        登记=命名空间登记(
            命名空间,
            模式对象,
            基线,
            生效,
            校验,
            自身.解析叠层(模式对象,基线,自身.获取用户节(命名空间),校验),
            0,
            [],
            选项['owner'] if 'owner' in 选项 and 选项['owner'] is not None else 自身.所属上下文.纤程,#自动页面策略按拥有者查
        )

        def 挂上()->可调用:
            自身._登记表[命名空间]=登记
            自身.ctx.广播(命名空间变化事件,命名空间)

            def 摘掉():
                自身._登记表.pop(命名空间,None)
                自身.ctx.广播(命名空间变化事件,命名空间)

            return 摘掉

        自身.ctx.副作用(挂上,'settings.register('+repr(str(命名空间))+')')
        return 设置作用域(自身,命名空间,登记)

    def 自动生成页(自身,登记:命名空间登记)->bool:
        '该实例有没有开自动生成设置页。configure 没登记过就按缺省真'
        拥有纤程=登记.拥有纤程
        if 拥有纤程 is None:
            return True
        写入=自身._呈现表[拥有纤程] if 拥有纤程 in 自身._呈现表 else None
        if 写入 is None:
            return True
        自动=写入.自动生成
        return True if 自动 is None else 自动 is True

    def 描述命名空间(自身,要脱敏:bool=False)->list:
        '每个已登记命名空间的描述。redactSecrets 为真时剥掉标了密钥的值'
        #逐个登记拼出描述；不要脱敏就直接收下
        结果=[]
        for 登记 in 自身._登记表.values():
            try:
                用户=自身.获取用户节(登记.命名空间)
            except 设置错误:
                用户=None
            基线=None if 登记.基线 is None else copy.deepcopy(登记.基线)
            分离用户=None if 用户 is None else copy.deepcopy(用户)
            值=登记.解析值
            基线出=基线
            用户出=分离用户
            密钥出=None
            if 要脱敏:
                #redactSecrets 为真时按模式剥掉密钥
                模式对象=登记.模式
                脱敏值=脱敏工具.计算脱敏(模式对象,登记.解析值)
                值=脱敏值.保留值
                if 基线 is not None:
                    基线出=脱敏工具.计算脱敏(模式对象,基线).保留值
                if 分离用户 is not None:
                    用户出=脱敏工具.计算脱敏(模式对象,分离用户).保留值
                密钥出=脱敏值.密钥
            模式=登记.模式.model_json_schema(ref_template='#/$defs/{model}')
            定义=dict(模式.pop('$defs',{}))
            模式.pop('title',None)
            模式['additionalProperties']=False
            if len(定义)>0:
                模式['$defs']=定义
            结果.append(命名空间描述(
                登记.命名空间,
                自身.自动生成页(登记),
                模式,
                值,
                登记.修订,
                登记.生效,
                基线出,
                用户出,
                密钥出,
            ))
        return 结果

    def 获取解析值(自身,命名空间:str)->object|None:
        '已登记则返回解析值，否则为空'
        登记=自身._登记表[命名空间] if 命名空间 in 自身._登记表 else None
        if 登记 is None:
            return None
        return 登记.解析值

    def 合并用户节(自身,命名空间:str,补丁:object,期望修订:int|None=None):
        '把补丁合并进用户层'
        return 自身.写入用户节(命名空间,补丁,'merge',期望修订)

    def 替换用户节(自身,命名空间:str,段落:object,期望修订:int|None=None):
        '整节替换用户节'
        return 自身.写入用户节(命名空间,段落,'replace',期望修订)

    def 按路径改写(自身,命名空间:str,操作列表:list,期望修订:int|None=None):
        '按路径改用户节'
        if not isinstance(操作列表,list):
            raise 设置错误(f'设置改写 "{命名空间}" 必须是路径操作列表')
        for 操作 in 操作列表:
            if (not json工具.是否普通对象(操作)) or (操作.get('op')!='set' and 操作.get('op')!='unset'):
                raise 设置错误(f'设置改写 "{命名空间}" 的每一项必须是 set 或 unset')
            路径=操作['path'] if 'path' in 操作 else None
            if (not isinstance(路径,list)) or any(not isinstance(路径段,str) for 路径段 in 路径):
                raise 设置错误(f'设置改写 "{命名空间}" 的路径必须是字符串列表')
        return 自身.写入用户节(命名空间,操作列表,'mutate',期望修订)

    def 写入用户节(自身,命名空间:str,输入:object,模式:str,期望修订:int|None=None):
        '校验后排进该命名空间的串行写链'
        #先定动词；未登记、已拆除或还不能落盘就拒绝
        if 模式=='merge':
            动词='update'
        elif 模式=='replace':
            动词='replace'
        else:
            动词='mutate'
        登记=自身._登记表[命名空间] if 命名空间 in 自身._登记表 else None
        if 登记 is None:
            raise 设置错误(f'设置命名空间 "{命名空间}" 未登记')
        if 自身.是否已停():
            raise 设置错误(f'设置服务已拆除，不能写入 "{命名空间}"')
        if not 自身.可写:
            raise 设置错误(f'设置还没上线：不能保存 "{命名空间}"，持久化写回未实现')
        if 模式=='mutate':
            载荷={'ops':输入}
        else:
            if not json工具.是否普通对象(输入):
                raise 设置错误(f'设置 {动词} "{命名空间}" 必须是普通对象')
            载荷=输入
        #环、非有限数和其他类型在克隆入口拒绝
        def 拒绝(标签:str,路径:str)->设置错误:
            return 设置错误(f'设置 {动词} "{命名空间}" 只能包含 JSON 数据（在 {路径} 发现{标签}）')

        def 克隆JSON形(根:object,拒绝:可调用)->object:
            '拷贝一份可持久化的 JSON。环、非有限数和其他类型在入口拒绝'
            访问中=set()

            def 克隆值(节点值:object,路径:str)->object:
                if 节点值 is None or isinstance(节点值,str) or isinstance(节点值,bool):
                    return 节点值
                if isinstance(节点值,(int,float)) and not isinstance(节点值,bool):
                    if not math.isfinite(节点值):
                        raise 拒绝('非有限数',路径)
                    return 节点值
                if isinstance(节点值,list):
                    标识=id(节点值)
                    if 标识 in 访问中:
                        raise 拒绝('循环引用',路径)
                    访问中.add(标识)
                    try:
                        return [克隆值(条目,路径+'['+str(下标)+']') for 下标,条目 in enumerate(节点值)]
                    finally:
                        访问中.discard(标识)
                if json工具.是否普通对象(节点值):
                    标识=id(节点值)
                    if 标识 in 访问中:
                        raise 拒绝('循环引用',路径)
                    访问中.add(标识)
                    try:
                        return {字段键:克隆值(条目,路径+'.'+字段键) for 字段键,条目 in 节点值.items()}
                    finally:
                        访问中.discard(标识)
                if type(节点值) is dict or type(节点值) is list:
                    拒绝名='非纯对象'
                else:
                    拒绝名=type(节点值).__name__
                raise 拒绝(拒绝名,路径)

            return 克隆值(根,'$')

        快照=克隆JSON形(载荷,拒绝)
        #锁内再查登记是否还在，然后合并、整节替换或按路径改写并提交
        with 自身._写锁:
            if 自身.是否已停():
                raise 设置错误(f'设置服务在执行 "{命名空间}" 的 {动词} 之前已拆除')
            if 命名空间 not in 自身._登记表 or 自身._登记表[命名空间] is not 登记:
                raise 设置错误(f'设置命名空间 "{命名空间}" 的登记在 {动词} 执行前已拆除')
            当前=自身.获取用户节(命名空间)
            if 当前 is None:
                当前={}
            if 期望修订 is not None and 期望修订!=登记.修订:
                raise 设置冲突错误(命名空间,期望修订,登记.修订)
            if 模式=='merge':
                段落=json工具.合并对象(当前,快照)
            elif 模式=='replace':
                段落=快照
            else:
                段落=当前
                def 应用路径操作(段落:dict,操作:dict)->dict:
                    '在一份已经分开的节上做一次 set 或 unset，返回新节'
                    路径=操作['path'] if 'path' in 操作 else None
                    动词=操作['op']
                    if 路径 is None or len(路径)==0:
                        if 动词=='unset':
                            return {}
                        根值=操作['value'] if 'value' in 操作 else None
                        if not json工具.是否普通对象(根值):
                            raise 设置错误('改写整节时，新的根必须是普通对象')
                        return dict(根值)
                    路径首段=路径[0]
                    其余=路径[1:]
                    if len(其余)==0:
                        if 动词=='set':
                            下一=dict(段落)
                            下一[路径首段]=操作['value'] if 'value' in 操作 else None
                            return 下一
                        return {字段键:条目 for 字段键,条目 in 段落.items() if 字段键!=路径首段}
                    孩子=段落[路径首段] if 路径首段 in 段落 else None
                    if not json工具.是否普通对象(孩子):
                        if 动词=='unset':
                            return 段落
                        下一=dict(段落)
                        下一[路径首段]=应用路径操作({},{'op':动词,'path':其余,'value':操作['value'] if 'value' in 操作 else None})
                        return 下一
                    下一=dict(段落)
                    下一[路径首段]=应用路径操作(孩子,{'op':动词,'path':其余,'value':操作['value'] if 'value' in 操作 else None})
                    return 下一
                for 操作 in 快照['ops']:
                    段落=应用路径操作(段落,操作)
            下一=自身.解析叠层(登记.模式,登记.基线,段落,登记.校验)
            自身.持久化用户节(命名空间,段落)
            自身._文档[命名空间]=段落
            if 命名空间 in 自身._登记表 and 自身._登记表[命名空间] is 登记 and not 自身.是否已停():
                自身.推进修订(登记,当前,段落)
                自身.提交解析值(登记,下一,'update')

    def 发布文档(自身,文档:dict,来源:str='provider'):
        '换上存储里的整份文档，再按命名空间重新解析'
        之前={}
        for 登记 in list(自身._登记表.values()):
            try:
                之前[登记.命名空间]=自身.获取用户节(登记.命名空间)
            except 设置错误:
                之前[登记.命名空间]=None
        自身._文档=文档
        for 登记 in list(自身._登记表.values()):
            try:
                下一=自身.解析叠层(登记.模式,登记.基线,自身.获取用户节(登记.命名空间),登记.校验)
            except Exception as 错误:
                自身.ctx.日志.警告('设置：命名空间 "%s" 的存档节无效，保留上一份可用值',登记.命名空间)
                自身.ctx.日志.警告(错误)
                continue
            先前节=之前[登记.命名空间] if 登记.命名空间 in 之前 else None
            自身.推进修订(登记,先前节,自身.获取用户节(登记.命名空间))
            自身.提交解析值(登记,下一,来源)

    def 获取用户节(自身,命名空间:str)->dict|None:
        '原始用户节。缺席为空，不是普通对象就拒绝'
        if 命名空间 not in 自身._文档:
            return None
        段落=自身._文档[命名空间]
        if not json工具.是否普通对象(段落):
            raise 设置错误(f'设置节 "{命名空间}" 必须是普通对象')
        return 段落

    def 解析叠层(自身,模式对象:object,基线:object,段落:object,校验:可调用|None=None)->object:
        '模式缺省，然后基线，然后用户层。校验通过才交出叠好的值'
        if 段落 is None:
            叠成=基线
        elif 基线 is None or not json工具.是否普通对象(基线) or not json工具.是否普通对象(段落):
            叠成=段落
        else:
            叠成=json工具.合并对象(基线,段落)
        模式对象.model_validate(叠成)
        if 校验 is not None:
            校验(叠成)
        return 叠成

    def 推进修订(自身,登记:命名空间登记,之前:object,之后:object):
        '原始节变了才把修订加一，并广播 document-updated'
        if json工具.json深度相等(之前,之后):
            return
        登记.修订=登记.修订+1
        自身.ctx.广播('settings/document-updated',登记.命名空间,登记.修订)

    def 提交解析值(自身,登记:命名空间登记,下一:object,上一:object,来源:str):
        '解析值变了才替换、通知观察者，并广播 settings/updated'
        上一=登记.解析值
        if json工具.json深度相等(下一,上一):
            return
        登记.解析值=下一
        for 观察者 in list(登记.观察者列表):
            if (not 观察者.活跃) or 自身.是否已停():
                continue
            try:
                观察者.回调(下一,上一)
            except Exception as 错误:
                自身.警告观察失败(登记.命名空间,错误)
        自身.ctx.广播('settings/updated',登记.命名空间,下一,上一,来源)

    def 警告观察失败(自身,命名空间:str,错误:Exception):
        '一个观察者失败不影响其余观察者'
        自身.ctx.日志.警告('设置：命名空间 "%s" 的观察者失败',命名空间)
        自身.ctx.日志.警告(错误)

@数据类
class 设置段钩子:
    '安装设置段时调用方交出的三个回调'
    设读取源:object
    变更时:object
    校验:object=None


class 设置段工具:
    '把组合入口接到 settings 命名空间'

    @staticmethod
    def 安装设置段(上下文:上下文,命名空间:str,模式对象:object,入口:object,钩子:设置段钩子):
        '有 settings 时用组合入口当基线登记，并把读取源指到作用域。服务卸下就回到入口'
        def 读取入口()->object:
            return 入口

        def 拆除():
            if 纤程工具.是否卸载中(上下文):
                return
            钩子.设读取源(读取入口)
            钩子.变更时()

        def 返回拆除器()->可调用:
            return 拆除

        def 接线(子上下文:上下文):
            选项={'base':入口,'owner':上下文.纤程}
            if 钩子.校验 is not None:
                选项['validate']=钩子.校验
            作用域=子上下文.settings.登记命名空间(命名空间,模式对象,选项)

            def 读取作用域值()->object:
                '设置层内部一律按字典存；pydantic 模式在交出去这一处收成模型实例'
                值=作用域.获取解析值()
                return 模式对象.model_validate(值)

            钩子.设读取源(读取作用域值)
            子上下文.副作用(返回拆除器)
            钩子.变更时()

            def 响应变更(下一:object|None=None,上一:object|None=None):
                if 纤程工具.是否卸载中(上下文):
                    return
                钩子.变更时()

            作用域.观察解析值(响应变更)

        上下文.依赖启动(['settings'],接线)


default=设置提供方
