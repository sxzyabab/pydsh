'运行中宿主半看到的白名单 ctx，以及受护服务与受护插件'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 是上下文
lazy from ...依赖.cordis import 能接配置,取入口,读协议槽,声明槽,显示名槽
lazy from ...内核.作用域 import 上下文作用域标签
lazy from .异常 import 宿主运行器错误
lazy from .门面_工具 import 动态工具门面工具
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '上下文动词','定时器动词','门面上下文工具',
    '受护服务','沙箱工具座位','动态宿主上下文',
]

上下文动词=frozenset([
    '副作用','监听','监听一次','提供服务','超时','间隔','节流','防抖',
])
定时器动词=frozenset(['超时','间隔','节流','防抖'])

class 门面上下文工具:
    '沙箱门面的拒绝、上下文构造与插件包装'

    @staticmethod
    def 拒绝门面(报告失败:可调用,消息:str)->object:
        '先报告再抛同一份错误'
        错误=宿主运行器错误(消息)
        报告失败(错误)
        raise 错误

    @staticmethod
    def 拒绝上下文返回(返回值:object,服务名:str,报告失败:可调用)->object:
        '服务返回 Context 则教学拒绝'
        if 返回值 is None or isinstance(返回值,(str,bytes,bool,int,float,dict,list,tuple,set)):
            return 返回值
        if 是上下文(返回值):
            return 门面上下文工具.拒绝门面(
                报告失败,
                f'服务 "{服务名}" 返回了 cordis Context，沙箱不暴露它。'
                '请通过自己的插件 ctx（ctx.监听 / ctx.提供服务 / ctx.tools.登记）'
                '和已注入的服务操作，不要拿另一份上下文。',
            )
        return 返回值

    @staticmethod
    def 沙箱上下文(上下文:上下文,报告失败:可调用)->动态宿主上下文:
        '构造运行中宿主半的门面'
        return 动态宿主上下文(上下文,报告失败)

    @staticmethod
    def 是否插件(插件值:object)->bool:
        '能不能取出入口。取法由 插件模块 一处说了算，这里不重认一遍名字'
        return 取入口(插件值) is not None

    @staticmethod
    def 受护插件(插件:object,报告失败:可调用)->dict:
        '把插件包成受门面约束的形态，并原样保留依赖与配置声明。三种入口只在怎么套沙箱上有差别，包装与声明搬运只写一遍'
        原入口=取入口(插件)
        if 原入口 is None:
            raise 宿主运行器错误('受护插件 收到的东西取不出入口：既不是类、函数，也没有 apply/应用')
        包装=dict(插件) if isinstance(插件,dict) else {}#字典形态保留原键
        if isinstance(原入口,type):
            '类插件由这里构造并跑完初始化：包成函数入口后 cordis 不会再替我们调初始化'
            def 沙箱入口(上下文:上下文,配置:object=None)->object:
                '沙箱上下文交给构造器，返回值与 cordis 对类插件的处理一致'
                沙箱=门面上下文工具.沙箱上下文(上下文,报告失败)
                实参=(沙箱,配置) if 能接配置(原入口) else (沙箱,)
                实例=原入口(*实参)
                初始化=getattr(实例,'初始化',None)
                return 初始化() if callable(初始化) else None
        else:
            def 沙箱入口(上下文:上下文,配置:object=None)->object:
                '函数与对象插件都只是把沙箱上下文换进去'
                return 原入口(门面上下文工具.沙箱上下文(上下文,报告失败),配置)
        显示名=读协议槽(显示名槽,插件)
        if isinstance(显示名,str) and 显示名!='':
            包装['name']=显示名
        else:
            备用=getattr(插件,'__name__',None)
            if isinstance(备用,str) and 备用!='':
                包装['name']=备用
            else:
                包装['name']='<匿名>'
        包装['apply']=沙箱入口
        for 槽 in 声明槽:
            值=读协议槽(槽,插件)#中文名与英文名都认
            if 值:
                包装[槽[0]]=值#只写英文键
        return 包装

class 受护服务:
    '方法转发后的返回值再过 Context 拒绝'
    def __init__(自身,服务:object,名:str,报告失败:可调用):
        '钉死真实服务'
        object.__setattr__(自身,'_服务',服务)
        object.__setattr__(自身,'_名',名)
        object.__setattr__(自身,'_报告失败',报告失败)

    def __call__(自身,*位置参数:object)->object:
        '可调用服务本身'
        结果=自身._服务(*位置参数)
        return 门面上下文工具.拒绝上下文返回(结果,自身._名,自身._报告失败)

    def __getattr__(自身,属性:str)->object:
        '读成员；函数包装后再拒绝 Context'
        值=getattr(自身._服务,属性)
        if callable(值):
            def 转发(*位置参数:object)->object:
                '转发并拒绝 Context 返回'
                结果=值(*位置参数)
                return 门面上下文工具.拒绝上下文返回(结果,自身._名,自身._报告失败)
            return 转发
        return 门面上下文工具.拒绝上下文返回(值,自身._名,自身._报告失败)

class 沙箱工具座位:
    '登记受标记工具；schemas/get 只给只读投影'
    def __init__(自身,上下文:上下文):
        '钉死真实上下文'
        自身._上下文=上下文

    def 登记(自身,工具:object)->object:
        '登记动态工具'
        return 动态工具门面工具.沙箱登记工具(自身._上下文,工具)

    def 诸模式(自身)->list:
        '作用域可见的模式投影'
        return 自身._上下文.tools.诸模式(上下文作用域标签.读取(自身._上下文))

    def 获取(自身,模式名:object)->object:
        '按名取模式视图，不交活定义'
        for 模式项 in 自身.诸模式():
            if 模式项.get('name')==模式名:
                return 模式项
        return None

class 动态宿主上下文:
    '运行中宿主半看到的白名单 ctx'
    def __init__(自身,真实:上下文,报告失败:可调用):
        '钉死真实上下文与失败报告'
        object.__setattr__(自身,'_真实',真实)
        object.__setattr__(自身,'_报告失败',报告失败)
        纤程=真实.纤程
        必需=纤程.依赖表
        可选=纤程.可选依赖表
        已声明=set(必需) if 必需 is not None else set()
        if 可选 is not None:
            已声明.update(可选)
        object.__setattr__(自身,'_已声明',已声明)
        object.__setattr__(自身,'_工具',沙箱工具座位(真实))

    def 获取服务(自身,名:str)->object:
        '可选查找，不要求声明'
        return 自身._读服务(名,False)

    def _拒绝读取(自身,属性:str)->object:
        '未声明服务与框架内部分教学'
        if 自身._真实.获取服务(属性,False) is not None:
            return 门面上下文工具.拒绝门面(
                自身._报告失败,
                f'服务 "{属性}" 未注入。请在插件上声明 inject: [\'{属性}\', …]，'
                '这样提供方卸载时 cordis 会停放该动态包。',
            )
        return 门面上下文工具.拒绝门面(
            自身._报告失败,
            f'沙箱 ctx 不暴露 "{属性}"。可用：ctx.tools.登记 / ctx.监听 / ctx.提供服务 / '
            '注入 timer 后的定时器助手，以及 inject 里声明的服务。'
            '框架内部（root、fiber、registry、extend、plugin 等）按设计不外露。',
        )

    def _读服务(自身,名:str,须声明:bool)->object:
        'tools 走座位；其余过 Context 拒绝'
        if 名=='tools':
            return 自身._工具
        if 须声明 and 名 not in 自身._已声明:
            return 自身._拒绝读取(名)
        服务=门面上下文工具.拒绝上下文返回(自身._真实.获取服务(名,False),名,自身._报告失败)
        if 服务 is None:
            return 服务
        if not isinstance(服务,(dict,list)) and not callable(服务) and not hasattr(服务,'__dict__'):
            return 服务
        return 受护服务(服务,名,自身._报告失败)

    def __getattr__(自身,属性:str)->object:
        'tools / 获取服务 / 白名单动词 / 已声明服务'
        if 属性=='tools':
            return 自身._工具
        if 属性=='获取服务':
            return 自身.获取服务
        if 属性 in 上下文动词:
            def 转发(*位置参数:object)->object:
                '惰性转发白名单动词'
                if 属性 in 定时器动词 and 'timer' not in 自身._已声明:
                    return 自身._拒绝读取('timer')
                方法=getattr(自身._真实,属性)
                return 方法(*位置参数)
            return 转发
        return 自身._读服务(属性,True)

    def __setattr__(自身,属性:str,值:object):
        '只读'
        门面上下文工具.拒绝门面(自身._报告失败,f'沙箱 ctx 只读，不能赋值 "{属性}"')

    def __contains__(自身,属性:object)->bool:
        '可见性：座位、动词（定时器须已声明 timer）、已声明服务'
        if 属性=='tools' or 属性=='获取服务':
            return True
        if not isinstance(属性,str):
            return False
        if 属性 in 上下文动词:
            if 属性 in 定时器动词 and 'timer' not in 自身._已声明:
                return False
            return True
        return 属性 in 自身._已声明

