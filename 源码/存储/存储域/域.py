'已打开的域：权威内存、一把写锁、耐久之后才发 domain/changed'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy import threading
lazy from collections.abc import MutableMapping
lazy from ...基础设施.通用工具 import 重载运算符
lazy from ..存储 import 存储错误,状态未知错误
lazy from .异常 import 域介质不支持错误,域缺键错误,域已关闭错误
lazy from .事件 import 域变更
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..存储 import 键值单元
    from .规范 import 域声明
__all__=['域实现','键值表','域全局']

未给缺省=sentinel('未给缺省')#区分 pop 没给缺省与给了 None


class 键值表(MutableMapping):
    '一张表的句柄。写进写锁，读只看内存'

    def __init__(自身,宿主:域实现,表名:str,记录:dict):
        '记下所属域、表名与这份记录映射。映射由域持有，表只是入口'
        自身._宿主=宿主
        自身._表名=表名
        自身._记录=记录

    @重载运算符('[]')
    def 取值(自身,键:str)->object|None:
        '缺席抛 KeyError。存在且值为 None 的记录同样返回 None'
        自身._宿主._断言可读()
        return 自身._记录[键]

    @重载运算符('[]=')
    def 写值(自身,键:str,值:object):
        '先落盘再改内存，然后发 put'

        def 作业():
            自身._宿主._单元.写记录(自身._表名,键,值)
            自身._记录[键]=值
            自身._宿主._发变更(自身._表名,键,'put',值)

        自身._宿主._入队(作业)

    @重载运算符('del[]')
    def 删值(自身,键:str):
        '键缺席时抛 KeyError'
        自身.pop(键)

    def pop(自身,键:str,缺省:object=未给缺省)->object:
        '同一把锁里读并删。给了缺省就不因缺席抛错'

        def 作业()->object:
            if 键 not in 自身._记录:
                if 缺省 is 未给缺省:
                    raise KeyError(键)
                return 缺省
            值=自身._记录[键]
            自身._宿主._单元.删记录(自身._表名,[键])
            del 自身._记录[键]
            自身._宿主._发变更(自身._表名,键,'deleted')
            return 值

        return 自身._宿主._入队(作业)

    def 删多(自身,键列表:list)->int:
        '一次后端批量删多条。整批落盘后才改内存并逐条广播，返回实际删掉的条数'

        def 作业()->int:
            存在键=[]
            for 键 in dict.fromkeys(键列表):
                if 键 in 自身._记录:
                    存在键.append(键)
            if len(存在键)==0:
                return 0
            自身._宿主._单元.删记录(自身._表名,存在键)
            for 键 in 存在键:
                del 自身._记录[键]
            for 键 in 存在键:
                自身._宿主._发变更(自身._表名,键,'deleted')
            return len(存在键)

        return 自身._宿主._入队(作业)

    def entries(自身)->list:
        '条目快照'
        自身._宿主._断言可读()
        return list(自身._记录.items())

    @property
    def size(自身)->int:
        '记录条数'
        自身._宿主._断言可读()
        return len(自身._记录)

    def __iter__(自身)->object:
        '按键迭代，与上游 Table 的遍历语义一致'
        自身._宿主._断言可读()
        return iter(list(自身._记录))

    def __len__(自身)->int:
        '记录条数'
        return 自身.size

    def 更新(自身,键:str,函数:可调用)->object:
        '在写锁里读改写。缺键拒绝；函数返回什么就落盘什么'

        def 作业()->object:
            if 键 not in 自身._记录:
                raise 域缺键错误(
                    f"域 '{自身._宿主.name}' 表 '{自身._表名}' 没有可更新的记录 '{键}'",
                )
            下一条=函数(自身._记录[键])
            自身._宿主._单元.写记录(自身._表名,键,下一条)
            自身._记录[键]=下一条
            自身._宿主._发变更(自身._表名,键,'put',下一条)
            return 下一条

        return 自身._宿主._入队(作业)


class 域全局:
    '全局槽句柄'

    def __init__(自身,宿主:域实现):
        '记下所属域'
        自身._宿主=宿主

    def get(自身)->object|None:
        '当前内存里的全局值'
        自身._宿主._断言可读()
        return 自身._宿主._全局值

    @重载运算符('r>>')
    def set(自身,值:object):
        '先落盘再改内存，table 和 key 都是空串'

        def 作业():
            自身._宿主._单元.写全局(值)
            自身._宿主._全局值=值
            自身._宿主._发变更('','','put',值)

        自身._宿主._入队(作业)


class 域实现:
    '域的唯一运行时。设施从校验过的快照构造它'

    def __init__(自身,上下文:上下文,声明:域声明,单元:键值单元,记录:dict,全局值:object,关闭钩子:可调用):
        '接上介质句柄与已校验记录。表句柄在这里一次建齐'
        自身.name=声明.名称
        自身._上下文=上下文
        自身._单元=单元
        自身._全局值=全局值
        自身._关闭钩子=关闭钩子
        自身._写锁=threading.Lock()
        自身._正在拆除=False
        自身._已关闭=False
        自身._失败=None
        自身._表={}
        for 表名,表记录 in 记录.items():
            自身._表[表名]=键值表(自身,表名,表记录)
        if 声明.全局 is not None:
            自身._全局句柄=域全局(自身)
        else:
            自身._全局句柄=None

    def __getattr__(自身,名称:str)->键值表:
        '已声明的表名可直接点读；未声明的名字抛 AttributeError'
        if 名称.startswith('_'):
            raise AttributeError(名称)
        表集合=自身.__dict__.get('_表')
        if 表集合 is None or 名称 not in 表集合:
            raise AttributeError(f"域 '{自身.__dict__.get('name')}' 没有表 '{名称}'")
        return 表集合[名称]

    @重载运算符('[]')
    def table(自身,名称:str)->键值表:
        '取已声明的表。未声明的名字是调用方错误'
        if 名称 not in 自身._表:
            raise 域介质不支持错误(f"域 '{自身.name}' 未声明表 '{名称}'")
        return 自身._表[名称]

    def close(自身):
        '拒绝新写，关掉单元，再把名字还给设施。重复关闭是空操作'
        with 自身._写锁:
            if 自身._已关闭:
                return
            自身._正在拆除=True
            自身._单元.close()
            自身._已关闭=True
            自身._关闭钩子()

    def _取全局槽(自身)->域全局:
        '未声明全局槽时拒绝。global 是关键字，属性在类体之后挂上去'
        if 自身._全局句柄 is None:
            raise 域介质不支持错误(f"域 '{自身.name}' 未声明全局槽")
        return 自身._全局句柄

    def _发变更(自身,表:str,键:str,操作:str,值:object=None):
        '耐久已经完成。广播及其中的监听器失败都降级为警告，不把这次写变成失败'
        try:
            自身._上下文.广播('domain/changed',域变更(自身.name,表,键,操作,值))
        except Exception as 错误:
            自身._上下文.日志.警告(f"域 '{自身.name}' 的 domain/changed 监听器失败: {错误}")

    def _入队(自身,作业:可调用)->object:
        '同一把锁里跑完一次写。后端报状态未知错误后，这个域的后续读写都抛那条错误'
        with 自身._写锁:
            if 自身._正在拆除:
                raise 域已关闭错误(f"域 '{自身.name}' 已关闭")
            if 自身._失败 is not None:
                raise 自身._失败
            try:
                return 作业()
            except 存储错误 as 错误:
                if isinstance(错误,状态未知错误):
                    自身._失败=错误
                raise

    def _断言可读(自身):
        '完全关闭后报域已关闭错误。隔离中的状态未知错误优先于正常读取'
        if 自身._已关闭:
            raise 域已关闭错误(f"域 '{自身.name}' 已关闭")
        if 自身._失败 is not None:
            raise 自身._失败


setattr(域实现,'global',property(域实现._取全局槽))
