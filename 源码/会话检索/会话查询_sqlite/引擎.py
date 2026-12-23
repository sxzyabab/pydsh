'SQLite FTS5 会话检索服务：打开索引、串行化、对账后查询'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from collections.abc import Callable as 可调用
import threading
import uuid
from dataclasses import replace as 替换
from ...依赖.cordis import 服务
from ..会话查询 import (
    会话查询已中止,会话查询索引失败,会话搜索未启用,会话不存在,
    会话查询引擎,
)
from .查询 import 归一化会话请求,归一化事件请求,请求指纹,生成摘要
from .观察 import 持久化绑定,目标观察
from .模式 import 打开检索数据库
from .常量 import 配置模式
from .检索数据 import (
    检索配置,游标载荷,事件命中,会话命中,检索页,
    错误详情,配置非法,索引已关闭,非法游标,解析配置,
)
from .索引对账 import 头绑定,行头,观察会话,观察活会话,物化持久快照,相同持久快照,相同会话id集,相同头
from .检索查询 import 分页,编码游标,解码游标,选中文档sql,选中文档参数
from .索引对账 import 行头,要求库,对账,观察稳定
from .检索查询 import 分页,编码游标,解码游标,查询会话,查询事件
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .查询 import 会话检索请求,事件检索请求

__all__=['Sqlite会话查询引擎','默认']

class Sqlite会话查询引擎(会话查询引擎):
    '在优先活会话语料上用 SQLite FTS5 做全文检索'
    依赖=['sessions']#与其它后端一样只依赖会话运行时
    Config=配置模式

    def __init__(自身,上下文:上下文,配置:dict):
        '构造 SQLite 检索后端'
        解析结果=解析配置(配置)
        super().__init__(上下文,解析结果.转字典())
        自身.配置=解析结果
        自身._实例=str(uuid.uuid4())
        自身._就绪=False
        自身._库=None
        自身._持久化绑定=持久化绑定(object(),None)
        自身._上次持久化身份=None
        自身._持久化纪元=0
        自身._全局世代=0
        自身._本地世代=0
        自身._已关闭=False
        自身._锁=threading.Lock()
        def 持久化安装(子上下文:上下文)->可调用:
            '记下当前持久化服务'
            服务实例=子上下文.sessionPersistence
            绑定=持久化绑定(object(),服务实例)
            自身._持久化绑定=绑定
            def 摘掉():
                # 只清这次装上的绑定，后来换上的不能清
                if 自身._持久化绑定 is 绑定:
                    自身._持久化绑定=持久化绑定(object(),None)
            return 摘掉
        纤程=上下文.依赖启动(['sessionPersistence'],持久化安装)
        def 创建拆除()->可调用:
            '返回拆除可选持久化 fiber 的清理器'
            def 拆除纤程():
                纤程.拆除()
            return 拆除纤程
        上下文.副作用(创建拆除,'sessionQuerySqlite.optionalPersistence')
        def 创建关闭()->可调用:
            '返回关闭索引的清理器'
            def 关闭():
                自身.关闭()
            return 关闭
        上下文.副作用(创建关闭,'sessionQuerySqlite.close')
        自身.__dict__[服务.初始化]=自身._初始化#Cordis 用 Service.init 这个槽

    def _初始化(自身):
        '启动时按 openAt 打开索引'
        if 自身.配置.打开时机=='startup':
            自身._确保就绪(None)

    def 搜索会话(自身,请求:dict,执行上下文:object=None)->检索页:
        '跨会话 FTS 检索'
        自身._校验检索已启用()
        归一请求=归一化会话请求(请求,自身.配置)
        信号=None
        def 搜索会话页():
            '执行一页会话检索'
            return 自身._搜索会话页(归一请求,信号)
        return 自身._串行化(信号,搜索会话页)

    def 搜索事件(自身,请求:dict,执行上下文:object=None)->检索页:
        '单会话 FTS 检索'
        自身._校验检索已启用()
        归一请求=归一化事件请求(请求,自身.配置)
        信号=None
        def 搜索事件页():
            '执行一页事件检索'
            return 自身._搜索事件页(归一请求,信号)
        return 自身._串行化(信号,搜索事件页)

    def 关闭(自身):
        '关闭索引'
        with 自身._锁:
            自身._已关闭=True
            if 自身._库 is not None:
                自身._库.close()
                自身._库=None
        return None

    def _校验检索已启用(自身):
        'openAt never 时拒绝全文检索'
        if 自身.配置.打开时机!='never':
            return
        raise 会话搜索未启用(
            '会话搜索已禁用：此部署把 session-query 索引的 openAt 配成了 "never"',
        )

    def _串行化(自身,信号:object,操作:可调用)->object:
        '串行执行检索操作'
        if 自身._已关闭:
            raise 索引已关闭()
        # 关闭也拿这把锁，进锁后再看一次，避免刚判开着就被关
        with 自身._锁:
            if 自身._已关闭:
                raise 索引已关闭()
            return 操作()

    def _确保就绪(自身,信号:object):
        '惰性打开索引'
        if 自身._就绪:
            return
        try:
            自身._库=打开检索数据库(自身.配置.路径,自身.配置.日志方式)
            行=自身._库.execute('SELECT global_generation FROM search_state WHERE singleton = 1').fetchone()
            # 打开时本地世代先与库里的全局世代对齐
            自身._全局世代=行['global_generation']
            自身._本地世代=行['global_generation']
            自身._就绪=True
        except BaseException as 错误:
            # 取消不包装，其余打开失败都记成索引失败
            if isinstance(错误,会话查询已中止):
                raise 错误
            raise 会话查询索引失败(
                f'session-search SQLite 索引打开失败：{错误详情(错误)}',
                原因=错误,
            )

    def _搜索会话页(自身,归一请求:会话检索请求,信号:object)->检索页:
        '执行一页会话检索'
        自身._确保就绪(信号)
        持久绑定=对账(自身,信号)
        世代=str(自身._全局世代)
        指纹=请求指纹(归一请求)
        偏移=0 if 归一请求.游标 is None else 解码游标(归一请求.游标,自身._实例,'sessions',指纹,世代)
        行列表=查询会话(自身,归一请求,偏移,持久绑定)
        def 会话下一游标(游标偏移:int)->str:
            '编码会话续页游标'
            return 编码游标(游标载荷(
                1,自身._实例,'sessions',指纹,世代,游标偏移,
            ).转字典())
        return 分页(行列表,归一请求.页大小,自身._会话命中,会话下一游标,偏移)

    def _搜索事件页(自身,归一请求:事件检索请求,信号:object)->检索页:
        '执行一页事件检索'
        自身._确保就绪(信号)
        持久绑定=对账(自身,信号)
        目标=自身._目标观察(归一请求.会话标识,持久绑定)
        指纹=请求指纹(归一请求)
        偏移=0 if 归一请求.游标 is None else 解码游标(归一请求.游标,自身._实例,'events',指纹,目标.世代标识)
        行列表=查询事件(自身,归一请求,偏移,持久绑定)
        def 事件下一游标(游标偏移:int)->str:
            '编码事件续页游标'
            return 编码游标(游标载荷(
                1,自身._实例,'events',指纹,目标.世代标识,游标偏移,
            ).转字典())
        页=分页(行列表,归一请求.页大小,自身._事件命中,事件下一游标,偏移)
        return 替换(页,会话头=目标.会话头,带会话头=True)

    def _目标观察(自身,会话号:str,持久化绑定:持久化绑定)->目标观察:
        '取目标会话头与游标世代'
        库=要求库(自身)
        活行=库.execute('''
            SELECT id AS session_id, version, created_at, cwd, parent_session, seed_length, delegation_depth, agent_preset, generation
            FROM temp.live_sessions WHERE id = ?
        ''',(会话号,)).fetchone()
        if 活行 is not None:
            return 目标观察(行头(活行),f'live:{活行["generation"]}')
        # 持久世代带上纪元，换了持久化服务之后旧游标会过期
        if 持久化绑定.服务 is not None:
            持久行=库.execute('''
                SELECT id AS session_id, version, created_at, cwd, parent_session, seed_length, delegation_depth, agent_preset, generation
                FROM persisted_sessions WHERE id = ?
            ''',(会话号,)).fetchone()
            if 持久行 is not None:
                return 目标观察(
                    行头(持久行),f'persisted:{自身._持久化纪元}:{持久行["generation"]}')
        raise 会话不存在(f'会话 {会话号!r} 不存在')

    def _会话命中(自身,行:object)->会话命中:
        '行→会话命中'
        return 会话命中(行头(行),行['live']==1,行['persisted']==1,自身._事件命中(行))

    def _事件命中(自身,行:object)->事件命中:
        '行→事件命中'
        return 事件命中(
            行['session_id'],行['seq'],行['type'],行['time'],行['surface'],
            生成摘要(行['marked_text'],自身.配置.摘要码点),
        )

default=Sqlite会话查询引擎
