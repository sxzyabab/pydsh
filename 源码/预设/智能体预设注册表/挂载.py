'预设的激活：在注册表铸造的作用域下装一棵内存加载器树，并审计它的行'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.工具 import 聚合错误,获取内部数据
lazy from ...模型后端.llm import 调用配置工具
lazy from ...依赖.loader import 插件树
lazy from ...内核.作用域 import 上下文作用域标签
lazy from .异常 import 预设注册表错误
if 仅类型检查:
    from ...依赖.cordis import 上下文,纤程
__all__=[
    '预设挂载','审计结果','预设树','纤程归属工具','挂载审计工具','按纤程取服务',
    '挂载预设',
]

class 预设树(插件树):
    '只存在于内存的加载器树，不写回配置文件'
    def __init__(自身,上下文:上下文):
        '建树后把拥有方原先的子树与子组还回去，免得预设行顶替声明方自己的树'
        拥有=上下文.纤程.插件配置
        子树=拥有.子树 if 拥有 is not None else None
        子组=拥有.子组 if 拥有 is not None else None
        插件树.__init__(自身,上下文)
        if 拥有 is not None:
            拥有.子树=子树
            拥有.子组=子组

    def 写入(自身):
        '内存树不持久化'
        return

@数据类(eq=False)
class 预设挂载:
    '一棵已激活的修订。同一个预设标识可以有多份，按修订区分'
    预设标识:str
    纤程:object
    加载器树:object
    作用域键:object

class 纤程归属工具:
    '按对象身份判断纤程是否落在某棵挂载子树里，并据此列出或取出服务'

    @staticmethod
    def 位于纤程内(纤程:纤程,根:纤程)->bool:
        """纤程是否就是根，或挂在根的子树里。

        判据是对象身份。纤程编号由每张注册表各自计数，两个根下的纤程会撞号，
        用它判会把别的运行时的服务算到本预设头上
        """
        当前=纤程
        while True:
            if 当前 is 根:
                return True
            父=当前.父上下文.纤程
            if 父 is 当前:
                return False
            当前=父

    @staticmethod
    def 已泄漏服务列表(上下文:上下文,挂载纤程:纤程)->list:
        """挂载子树写进根隔离域的服务名，按名排序。

        没有 isolate 的提供方把实现存在根为该服务名登记的那个标签下，正好是这里的比较；
        在 isolate 域里的提供方存的是域私有标签，因此正确地不出现在这里
        """
        存储=上下文.反射.存储
        根隔离=获取内部数据(上下文.根,'属性链')['隔离']
        泄漏名=[]
        for 标签,实现 in list(存储.items()):
            if 实现 is None:
                continue
            if not 纤程归属工具.位于纤程内(实现.纤程,挂载纤程):
                continue
            if 根隔离.get(实现.名称) is 标签:
                泄漏名.append(实现.名称)
        泄漏名.sort()
        return 泄漏名

def 按纤程取服务(上下文:上下文,挂载纤程:纤程,名称:str)->object|None:
    """该挂载子树在自己作用域里提供的那个服务实现。

    与 已泄漏服务列表 读同一个归属关系，方向相反：那里列的是发布到根域的服务，
    这里取的是这棵子树发布的任意一处，含它隔离开来的那份
    """
    存储=上下文.反射.存储
    for 实现 in list(存储.values()):
        if 实现 is None:
            continue
        if 实现.名称!=名称:
            continue
        if 纤程归属工具.位于纤程内(实现.纤程,挂载纤程):
            return 实现.值
    return None

@数据类(eq=False)
class 审计结果:
    '一棵已挂载树的审计结果'
    失败行:list
    待定行:list

class 挂载审计工具:
    '把已挂载树的失败行、待定行和挂载失败文本收成可展示的诊断'

    @staticmethod
    def 行标注(插件配置对象:object)->str:
        '诊断行前缀：编号与插件名'
        选项=插件配置对象.选项
        return str(选项['id'] if 'id' in 选项 else None)+' ('+str(选项['name'] if 'name' in 选项 else None)+')'

    @staticmethod
    def 挂载细节(错误:object)->str:
        '一行一条原因的挂载失败文本。插件可能抛聚合，也可能把聚合挂在 cause 上'
        if not isinstance(错误,BaseException):
            return str(错误)
        分支=细节分支(错误)
        if len(分支)==0:
            return str(错误)
        行=[str(错误)]
        for 成员 in 分支:
            行.append('- '+挂载审计工具.挂载细节(成员).replace('\n','\n  '))
        return '\n'.join(行)

    @staticmethod
    def 审计行列表(树:object)->审计结果:
        """已启用行的两类问题。

        失败行是从未启动或启动时抛错的；待定行等的是这份组合没有供给的服务，
        宿主那边后来补上了服务，它就会自己激活
        """
        失败=[]
        待定=[]
        for 插件配置对象 in 树.列出插件配置():
            if 插件配置对象.已禁用:
                continue
            纤程=插件配置对象.纤程
            标注=挂载审计工具.行标注(插件配置对象)
            if 纤程 is None:
                失败.append(标注+': 从未启动')
                continue
            try:
                纤程.等待()
            except BaseException as 错误:
                失败.append(标注+': '+挂载审计工具.挂载细节(错误))
                continue
            缺失=[名称 for 名称 in 纤程.依赖表 if 纤程.所属上下文.获取服务(名称,False) is None]
            if len(缺失)>0:
                待定.append(标注+': 正在等待 '+', '.join(缺失))
        return 审计结果(失败,待定)

def 细节分支(错误:object)->list:
    '自身消息未覆盖的聚合成员'
    if isinstance(错误,聚合错误):
        return 错误.错误列表
    起因=错误.__cause__ if isinstance(错误,BaseException) else None
    if isinstance(起因,聚合错误):
        return 起因.错误列表
    if isinstance(错误,ExceptionGroup):
        return list(错误.exceptions)
    return []

def 挂载预设(上下文:上下文,标识:str,插件列表:list)->预设挂载:
    """在注册表铸造的作用域下装一棵修订，并当场审计。

    失败行与根域泄漏拒绝挂载；等待宿主服务的行保持挂载，它的诊断由注册表每次读取重审
    """
    if 上下文作用域标签.读取(上下文) is None:
        raise 预设注册表错误('挂载智能体预设需要作用域')
    上下文.纤程.等待()
    树=预设树(上下文)

    def 停树效果()->可调用:
        '卸载时停掉根组'
        def 停树():
            '停止子插件配置'
            树.根组.停止()
        return 停树

    上下文.副作用(停树效果,'agent-preset.tree')
    树.根组.更新(调用配置工具.结构化克隆(插件列表))
    审计=挂载审计工具.审计行列表(树)
    泄漏名=纤程归属工具.已泄漏服务列表(上下文,上下文.纤程)
    if len(审计.失败行)>0:
        raise 预设注册表错误('\n'.join(审计.失败行))
    if len(泄漏名)>0:
        raise 预设注册表错误('预设服务需要隔离域: '+', '.join(泄漏名))
    return 预设挂载(标识,上下文.纤程,树,上下文作用域标签.读取(上下文))
