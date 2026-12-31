'设置表单的暂存模型与外壳。模型是数据，读、写、保存都收在模型的方法上；外壳把这一轮的宿主态与字段坑摆成描述树'
from __future__ import annotations
lazy from dataclasses import dataclass
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge import JavaScript对象
lazy from pywebbridge.元素 import button,div,p,元素
lazy from ..组件 import 组件
lazy from ..异常 import 去掉绝对路径
lazy from .样式_设置表单 import 样式模块,所有样式
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=[
    '解析结果','字段规格','密钥规格','草稿','计划项',
    '设置表单模型',
    '设置表单外壳','插件设置页','设置表单变了','所有样式',
]

设置表单变了='ui-settings-form/changed'#表单暂存或重读后广播，界面按名字订阅


@dataclass(frozen=True)
class 解析结果:
    '一次草稿解析的结果。清除为真表示这一栏要从设置里删掉，否则取取值'
    清除:bool
    取值:object=None


@dataclass(frozen=True)
class 字段规格:
    '格式化出草稿，解析出写入或非法。'
    名称:str
    格式化:可调用
    解析:可调用

    @staticmethod
    def 数字字段(名称:str)->字段规格:
        '数字字段。空草稿清除；非有限数字挡住保存'

        def 格式化(值:object)->str:
            '宿主值变成草稿文本。布尔不是数'
            if type(值) is bool:
                return ''
            if type(值) in (int,float):
                return str(值)
            return ''

        def 解析(文本:str)->解析结果|None:
            '草稿文本变成写入。解析不出数时返回 None'
            修剪=文本.strip()
            if 修剪=='':
                return 解析结果(清除=True)
            try:
                if any(符 in 修剪 for 符 in '.eE'):
                    数值=float(修剪)
                else:
                    数值=int(修剪)
            except ValueError:
                return None
            if type(数值) is float and (数值!=数值 or 数值==float('inf') or 数值==float('-inf')):
                return None
            return 解析结果(清除=False,取值=数值)
        return 字段规格(名称=名称,格式化=格式化,解析=解析)

    @staticmethod
    def 文本字段(名称:str)->字段规格:
        '文本字段。空草稿清除，与复位同一手势'

        def 格式化(值:object)->str:
            '宿主值变成草稿文本，非字符串一律空'
            return 值 if type(值) is str else ''

        def 解析(文本:str)->解析结果:
            '草稿文本修剪后成写入，空则清除'
            修剪=文本.strip()
            if 修剪=='':
                return 解析结果(清除=True)
            return 解析结果(清除=False,取值=修剪)
        return 字段规格(名称=名称,格式化=格式化,解析=解析)


@dataclass(frozen=True)
class 密钥规格:
    '一个只写字段的写入动作。密钥不参与草稿比较，写了就交给宿主'
    名称:str
    写入:可调用

    @classmethod
    def 只写字段(类,名称:str,写入:可调用)->密钥规格:
        '只写字段。写入收到修剪后的非空文本，返回宿主是否接受'
        return 类(名称=名称,写入=写入)

    def 绑定写入(自身,值:str)->可调用:
        '把一个密钥与这一次的文本收成可调用项'
        def 写入项()->object:
            '交给宿主判断收不收'
            return 自身.写入(值)
        return 写入项


@dataclass(frozen=True)
class 草稿:
    '一个字段这一轮的草稿。清除为真表示复位'
    文本:str
    清除:bool


@dataclass(frozen=True)
class 计划项:
    '一次保存里的一项。操作与附加写入都为空表示这一项非法，挡住整次保存'
    字段名:str
    操作:dict|None=None
    附加写入:可调用|None=None

    def 非法(自身)->bool:
        '既没有设置写入也没有附加动作，说明草稿解析不出来'
        return 自身.操作 is None and 自身.附加写入 is None


@dataclass
class 设置表单模型:
    '一份设置命名空间的暂存。字段归这份数据，业务动作由本类的方法完成'
    上下文:object
    作用域:object
    规格表:dict
    密钥表:dict
    暂存:dict
    保存中:bool
    失败:bool
    退订:可调用|None

    def 变了(自身):
        '一次变化广播一次，订阅者按它重算'
        自身.上下文.广播(设置表单变了)

    @classmethod
    def 新建(类,上下文:上下文,作用域:object,规格表:list|tuple,密钥表:list|tuple=())->设置表单模型:
        '把作用域与字段规格收成一份暂存。重读订阅跟着模型走，由 拆除 释放'
        模型=类(
            上下文=上下文,
            作用域=作用域,
            规格表={规格.名称:规格 for 规格 in 规格表},
            密钥表={规格.名称:规格 for 规格 in 密钥表},
            暂存={},
            保存中=False,
            失败=False,
            退订=None,
        )

        def 作用域变化():
            '镜像重读后广播表单变化'
            模型.变了()
        模型.退订=上下文.configForms.订变化(作用域变化)
        return 模型

    def 外壳(自身)->dict:
        '组件共用的宿主态与保存预览。键名是组件协议，保持英文'
        描述=自身.作用域.读描述()
        计划=自身.保存计划()
        非法=False
        for 项 in 计划:
            if 项.非法():
                非法=True
                break
        return {
            'available':描述['status']=='ready',
            'writable':描述['writable'],
            'dirty':len(计划)>0,
            'invalid':非法,
            'saving':自身.保存中,
            'failed':自身.失败,
        }

    def 字段(自身,名称:str)->dict:
        '组件读的一栏视图：草稿文本、是否覆盖、是否非法。键名是组件协议，保持英文'
        暂=自身.暂存.get(名称)
        if 名称 in 自身.密钥表:
            return {
                'text':'' if 暂 is None else 暂.文本,
                'overridden':False,
                'invalid':False,
            }
        规格=自身.规格表[名称]
        if 暂 is None:
            return {
                'text':规格.格式化(自身.节值(名称)),
                'overridden':自身.已存(名称),
                'invalid':False,
            }
        写入=解析结果(清除=True) if 暂.清除 else 规格.解析(暂.文本)
        return {
            'text':暂.文本,
            'overridden':写入 is not None and not 写入.清除,
            'invalid':写入 is None,
        }

    def 节值(自身,名称:str)->object:
        '宿主当前接受值里的这一项'
        值=自身.作用域.已接受值()
        if 值 is None:
            return None
        return 值.get(名称)

    def 基值(自身,名称:str)->object:
        '宿主声明默认值里的这一项'
        值=自身.作用域.读描述()['base']
        if 值 is None:
            return None
        return 值.get(名称)

    def 已存(自身,名称:str)->bool:
        '宿主用户层里有没有显式写过这一项'
        用户=自身.作用域.读描述()['user']
        if 用户 is None:
            return False
        return 名称 in 用户

    def 动作(自身)->dict:
        '槽位注入的四个动作。键名是注入协议，保持英文'
        def 编辑(名称:str,文本:str):
            '记下一次编辑'
            自身.入暂(名称,草稿(文本=文本,清除=False))

        def 复位字段(名称:str)->str:
            '按宿主默认值复位这一栏，返回复位后该显示的文本'
            规格=自身.规格表[名称]
            自身.入暂(名称,草稿(文本=规格.格式化(自身.基值(名称)),清除=True))
            return 自身.字段(名称)['text']

        def 丢弃():
            '丢掉全部暂存与保存失败'
            if len(自身.暂存)==0 and not 自身.失败:
                return
            自身.暂存.clear()
            自身.失败=False
            自身.变了()

        def 保存本模型():
            '保存这一份模型的暂存'
            自身.保存()
        return {'edit':编辑,'resetField':复位字段,'save':保存本模型,'discard':丢弃}

    def 保存(自身):
        '写入全部暂存，再按宿主接受结果收尾'
        #空计划、保存中、不可写或含非法项时直接返回
        计划=自身.保存计划()
        描述=自身.作用域.读描述()
        if len(计划)==0 or 自身.保存中 or not 描述['writable']:
            return
        for 项 in 计划:
            if 项.非法():
                return
        #mutate 与附加写入都成功才清暂存
        自身.保存中=True
        自身.失败=False
        自身.变了()
        try:
            操作表=[项.操作 for 项 in 计划 if 项.操作 is not None]
            落地=len(操作表)==0 or 自身.作用域.按路径改写(操作表)
            if not 落地:
                自身.失败=True
                return
            for 项 in 计划:
                if 项.附加写入 is not None:
                    落地=bool(项.附加写入()) and 落地
            if 落地:
                自身.暂存.clear()
            自身.失败=not 落地
        except Exception as 错误:
            自身.失败=True
            说明=去掉绝对路径(错误)
            raise RuntimeError(type(错误).__name__ if 说明=='' else 说明) from None
        finally:
            #无论成败都清保存中并广播
            自身.保存中=False
            自身.变了()

    def 入暂(自身,名称:str,草稿项:草稿):
        '记下一次编辑'
        自身.暂存[名称]=草稿项
        自身.失败=False
        自身.变了()

    def 保存计划(自身)->list:
        '保存将执行的写入。解析不出的项也留在计划里，用来挡住保存'
        计划=[]
        for 名称,暂 in 自身.暂存.items():
            #密钥非空才附加写入
            密钥=自身.密钥表.get(名称)
            if 密钥 is not None:
                值=暂.文本.strip()
                if 值!='':
                    计划.append(计划项(
                        字段名=名称,
                        附加写入=密钥.绑定写入(值),
                    ))
                continue
            #清除且已存才 unset；文本与宿主相同则跳过
            规格=自身.规格表[名称]
            if 暂.清除:
                if 自身.已存(名称):
                    计划.append(计划项(字段名=名称,操作={'op':'unset','path':[名称]}))
                continue
            if 暂.文本==规格.格式化(自身.节值(名称)):
                continue
            写入=规格.解析(暂.文本)
            #解析失败留空项，清除则 unset，否则 set
            if 写入 is None:
                计划.append(计划项(字段名=名称))
            elif 写入.清除:
                计划.append(计划项(字段名=名称,操作={'op':'unset','path':[名称]}))
            else:
                计划.append(计划项(
                    字段名=名称,
                    操作={'op':'set','path':[名称],'value':写入.取值},
                ))
        return 计划

    def 拆除(自身):
        '释放登记在模型上的订阅'
        退订=自身.退订
        自身.退订=None
        if 退订 is not None:
            退订()


class 设置表单外壳(div):
    '不可用时只画说明，否则摆字段坑和底栏。按钮只看状态。'
    def __init__(自身,状态:dict,控件:list,丢弃:可调用,保存:可调用):
        根属性={'class':'form','data-dsh-css':样式模块}
        if 状态['available'] is not True:
            super().__init__(根属性,
                p({'class':'unavailable','data-dsh-css':样式模块,'role':'status'},
                    '该插件当前未加载，暂时无法配置。'))
            return
        可写=状态['writable'] is True
        子节点列=[]
        if not 可写:
            子节点列.append(p({'class':'readOnly','data-dsh-css':样式模块,'role':'status'},
                '本部署的设置为只读。'))
        子节点列.append(div({},*控件))
        子节点列.append(div({'class':'footer','data-dsh-css':样式模块},
            *自身.底栏(状态,可写,丢弃,保存)))
        super().__init__(根属性,*子节点列)

    def 底栏(自身,状态:dict,可写:bool,丢弃:可调用,保存:可调用)->list:
        '失败说明、放弃修改与保存三块。可用性都由这一轮的状态算'
        #失败时先放说明
        底栏=[]
        if 状态['failed'] is True:
            底栏.append(p({'class':'failed','data-dsh-css':样式模块,'role':'status'},
                '本部署没有接受这些值，已保留供你修改。'))
        #脏了才给放弃修改，保存中则禁用
        if 状态['dirty'] is True:
            丢弃属性={
                'type':'button',
                'class':'discard',
                'data-dsh-css':样式模块,
                '被点击时':自身.点击按钮(丢弃),
            }
            if 状态['saving'] is True:
                丢弃属性['disabled']=True
            底栏.append(button(丢弃属性,'放弃修改'))
        #保存钮看脏、合法、非保存中且可写
        可保存=(
            状态['dirty'] is True
            and 状态['invalid'] is not True
            and 状态['saving'] is not True
            and 可写
        )
        保存属性={
            'type':'button',
            'class':'save',
            'data-dsh-css':样式模块,
            '被点击时':自身.点击按钮(保存),
        }
        if not 可保存:
            保存属性['disabled']=True
        保存文本='保存中…' if 状态['saving'] is True else '保存'
        底栏.append(button(保存属性,保存文本))
        return 底栏

    def 点击按钮(自身,动作:可调用)->可调用:
        '桥把事件一并交来，动作不收参数'
        def 点击(_事件:JavaScript对象|None=None):
            动作()
        return 点击


@dataclass(frozen=True)
class 插件设置页规格:
    '一轮插件设置页的只读形状。视图只认 summary 与其余视图'
    视图:str
    表单:object
    丢弃:可调用
    保存:可调用

    @classmethod
    def 从份额(类,属性:dict)->插件设置页规格:
        '份额只在这里读一次。view、表单、两个动作都必填'
        if type(属性) is not dict:
            raise TypeError('插件设置页份额必须是 dict')
        视图=属性['view']
        return 类(
            视图='' if 视图 is None else str(视图),
            表单=属性['表单'],丢弃=属性['discard'],保存=属性['save'],
        )


class 插件设置页(组件):
    '插件设置页的共用形状。摘要视图只有一句说明，其余视图把字段坑摆进共享表单'
    必需份额=('view','表单','discard','save')
    __样式表__=所有样式
    __监听事件__=(设置表单变了,)#暂存或宿主重读时刷新，字段实例与坑由渲染器保住

    def 取快照(自身)->dict:
        '这一轮的设置快照。渲染与子组件读同一份'
        return 插件设置页规格.从份额(自身.属性).表单.读()

    def 子组件(自身)->tuple:
        '摘要视图与插件不可用时都不建字段，其余交给子类'
        规格=插件设置页规格.从份额(自身.属性)
        if 规格.视图=='summary':
            return ()
        状态=规格.表单.读()
        if not 状态['available']:
            return ()
        return 自身.声明字段(状态)

    def 声明字段(自身,状态:dict)->tuple:
        '这一页的字段子组件声明。子类实现'
        raise NotImplementedError(type(自身).__name__+' 没有实现 声明字段')

    def 摘要句(自身)->str:
        '摘要视图那一句说明。子类实现'
        raise NotImplementedError(type(自身).__name__+' 没有实现 摘要句')

    def 组合页面(自身,摘要:str)->元素:
        '摘要视图一行说明，其余视图按 子组件 声明的顺序把字段坑摆进共享表单'
        规格=插件设置页规格.从份额(自身.属性)
        if 规格.视图=='summary':
            return div({},摘要)
        控件=[自身.取坑(项[0]) for 项 in 自身.子组件()]
        return 设置表单外壳(规格.表单.读(),控件,规格.丢弃,规格.保存)

    def 渲染(自身)->元素:
        '整页交给 组合页面，摘要句由子类给'
        return 自身.组合页面(自身.摘要句())

    def 拆除(自身):
        '离开页面时丢掉暂存，再走基类'
        插件设置页规格.从份额(自身.属性).丢弃()
        super().拆除()
