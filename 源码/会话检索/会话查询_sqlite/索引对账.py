'索引对账：把索引与当前语料对齐，写持久与活两侧的会话与文档'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import hashlib
lazy from dataclasses import dataclass as 数据类
lazy from ...基础设施.通用工具 import 紧凑json编码,字节转base64url,utf8字节数
lazy from ...模型后端.llm import 调用配置工具
lazy from ...内核.会话 import 会话事件
lazy from ..会话查询 import (
    会话查询错误,会话查询已中止,会话查询索引失败,会话持久化失败,
    会话头检查,搜索文档构建工具,
)
lazy from .观察 import 持久化绑定,会话观察,持久快照,稳定观察,活替换批次
lazy from .查询 import 检索查询工具
lazy from .常量 import 稳定观察尝试次数
lazy from .检索数据 import 检索数据工具
if 仅类型检查:
    from ....内核.会话 import 会话

__all__=[
    '索引对账工具',
]

class 索引对账工具:
    '围绕索引对账时会话观察、库访问与文档写入的操作'

    @staticmethod
    def 头绑定(会话头:dict,继承事件数:int)->list:
        '会话头 INSERT 绑定顺序；仅 isSeeded 时把 inheritedEventCount 写入 seed_length 列'
        return [
            会话头['id'],会话头['version'],会话头['createdAt'],
            会话头['cwd'] if 'cwd' in 会话头 else None,会话头['parentSession'] if 'parentSession' in 会话头 else None,
            继承事件数 if 'isSeeded' in 会话头 and 会话头['isSeeded'] else None,
            会话头['delegationDepth'] if 'delegationDepth' in 会话头 else None,会话头['agentPreset'] if 'agentPreset' in 会话头 else None,
        ]

    @staticmethod
    def 行头(行:object)->dict:
        'SQLite 行转会话头'
        会话头={'version':行['version'],'id':行['session_id'],'createdAt':行['created_at'],'isSeeded':行['seed_length'] is not None}#seed_length 非空才是种子
        if 行['cwd'] is not None:
            会话头['cwd']=行['cwd']
        if 行['parent_session'] is not None:
            会话头['parentSession']=行['parent_session']
        if 行['delegation_depth'] is not None:
            会话头['delegationDepth']=行['delegation_depth']
        if 行['agent_preset'] is not None:
            会话头['agentPreset']=行['agent_preset']
        return 会话头

    @staticmethod
    def 观察会话(会话头:dict,继承事件数:int,事件列表:tuple|list)->会话观察:
        '观察一条会话并生成指纹'
        分离头=调用配置工具.结构化克隆(会话头)
        分离事件=[事件.转字典() for 事件 in 事件列表]
        文档列表=搜索文档构建工具.构建(分离头['id'],事件列表)
        指纹=字节转base64url(hashlib.sha256(紧凑json编码(
            {'header':分离头,'inheritedEventCount':继承事件数,'events':分离事件},排序键=True).encode('utf-8'),
        ).digest())
        return 会话观察(分离头,继承事件数,文档列表,指纹)

    @staticmethod
    def 物化持久快照(快照列表:object)->dict:
        '物化持久快照映射'
        if not isinstance(快照列表,list):
            raise 会话持久化失败('持久化快照必须是数组')
        结果={}
        for 快照 in 快照列表:
            修订=快照['revision'] if 'revision' in 快照 else None
            if not isinstance(修订,str):
                raise 会话持久化失败('持久化快照的修订必须是字符串')
            会话头=调用配置工具.结构化克隆(快照['header'])
            标识=会话头['id']
            if 标识 in 结果:
                raise 会话持久化失败(f'持久化服务列出了重复会话 {标识!r}')
            结果[标识]=持久快照(会话头,修订)
        return 结果

    @staticmethod
    def 要求库(引擎:object)->object:
        '取已打开库'
        if 引擎._库 is None:
            raise 检索数据工具.索引已关闭()
        return 引擎._库

    @staticmethod
    def 删除会话(引擎:object,来源:str,标识:str):
        '从持久或活索引删会话'
        库=索引对账工具.要求库(引擎)
        if 来源=='persisted':
            库.execute('DELETE FROM persisted_docs WHERE session_id = ?',(标识,))
            库.execute('DELETE FROM persisted_sessions WHERE id = ?',(标识,))
        else:
            库.execute('DELETE FROM temp.live_docs WHERE session_id = ?',(标识,))
            库.execute('DELETE FROM temp.live_sessions WHERE id = ?',(标识,))

    @staticmethod
    def 写入文档(引擎:object,表名:str,文档列表:list):
        '把一份观察出的搜索文档逐条插进指定表'
        插入=索引对账工具.要求库(引擎).cursor()
        for 文档 in 文档列表:
            文本=检索查询工具.清洗Fts文本(文档.文本)
            插入.execute(
                f'INSERT INTO {表名} (text, session_id, seq, type, time, surface, codepoint_length) VALUES (?, ?, ?, ?, ?, ?, ?)',
                (文本,文档.会话号,文档.序号,文档.类型,
                 文档.时间,文档.表面,utf8字节数(文本)),
            )
        索引对账工具.要求库(引擎).commit()

    @staticmethod
    def 对账(引擎:object,信号:object)->持久化绑定:
        '把索引与当前语料对账'
        # 先读索引里的持久行和活行，再观察此刻的语料
        库=索引对账工具.要求库(引擎)
        持久行列表=库.execute('SELECT id, revision, generation FROM persisted_sessions').fetchall()
        活行列表=库.execute('SELECT id, fingerprint, persisted, generation FROM temp.live_sessions').fetchall()
        持久按id={行['id']:行 for 行 in 持久行列表}
        活按id={行['id']:行 for 行 in 活行列表}
        观察=None
        for 尝试 in range(稳定观察尝试次数):
            # 这一轮的绑定、快照和活会话集合必须前后是同一份，否则重试
            持久化绑定=引擎._持久化绑定
            持久化=持久化绑定.服务
            初始活=set(会话.header['id'] for 会话 in 引擎.ctx.sessions.列出())
            持久映射={}
            if 持久化 is not None:
                try:
                    可复用索引=引擎._上次持久化身份 is None or 引擎._上次持久化身份 is 持久化绑定.身份
                    前快照=持久化.列出快照(信号)
                    持久映射=索引对账工具.物化持久快照(前快照)
                    for 条目 in 持久映射.values():
                        标识=条目.会话头['id']
                        # 修订没变，或这份会话正在活着，就不读持久事件
                        if 可复用索引 and 标识 in 持久按id and 持久按id[标识]['revision']==条目.修订:
                            continue
                        if 标识 in 初始活 or 引擎.ctx.sessions.获取(标识) is not None:
                            continue
                        检查结果=持久化.检查(标识,信号)
                        会话头检查.兼容(条目.会话头,检查结果['meta'])
                        持久映射[标识]=条目.带上(索引对账工具.观察会话(
                            检查结果['meta'],检查结果['inheritedEventCount'] if 'inheritedEventCount' in 检查结果 else 0,
                            [会话事件.从原始(事件) for 事件 in 检查结果['events']]))
                    后快照=持久化.列出快照(信号)
                    后映射=索引对账工具.物化持久快照(后快照)
                    快照相同=True
                    if len(持久映射)!=len(后映射):
                        快照相同=False
                    else:
                        for 标识,第一条 in 持久映射.items():
                            if 标识 not in 后映射:
                                快照相同=False
                                break
                            第二条=后映射[标识]
                            if 第二条 is None:
                                快照相同=False
                                break
                            左=第一条.会话头
                            右=第二条.会话头
                            头相同=(
                                左['version']==右['version']
                                and 左['id']==右['id']
                                and 左['createdAt']==右['createdAt']
                                and (左['cwd'] if 'cwd' in 左 else None)==(右['cwd'] if 'cwd' in 右 else None)
                                and (左['parentSession'] if 'parentSession' in 左 else None)==(右['parentSession'] if 'parentSession' in 右 else None)
                                and (('isSeeded' in 左 and 左['isSeeded'] is True)==('isSeeded' in 右 and 右['isSeeded'] is True))
                                and (左['delegationDepth'] if 'delegationDepth' in 左 and 左['delegationDepth'] is not None else 0)==(右['delegationDepth'] if 'delegationDepth' in 右 and 右['delegationDepth'] is not None else 0)
                                and (左['agentPreset'] if 'agentPreset' in 左 else None)==(右['agentPreset'] if 'agentPreset' in 右 else None)
                            )
                            if 第一条.修订!=第二条.修订 or not 头相同:
                                快照相同=False
                                break
                    if not 快照相同:
                        continue
                    if 引擎._持久化绑定 is not 持久化绑定:
                        continue
                except BaseException as 错误:
                    # 取消和已经是查询错误的原样抛；绑定换了就重试
                    if isinstance(错误,会话查询已中止):
                        raise 错误
                    if 引擎._持久化绑定 is not 持久化绑定:
                        continue
                    if isinstance(错误,会话查询错误):
                        raise 错误
                    raise 会话持久化失败(
                        f'会话检索观察持久化失败: {检索数据工具.错误详情(错误)}',
                        原因=错误,
                    )
            活映射={}
            for 会话 in 引擎.ctx.sessions.列出():
                观察结果=索引对账工具.观察会话(会话.header,会话.inheritedEventCount,会话.events)
                耐久标识=观察结果.会话头['id']
                耐久=持久映射[耐久标识] if 耐久标识 in 持久映射 else None
                if 耐久 is not None:
                    会话头检查.兼容(观察结果.会话头,耐久.会话头)
                活映射[观察结果.会话头['id']]=观察结果
            活集相同=True
            if len(初始活)!=len(活映射):
                活集相同=False
            else:
                for 标识 in 初始活:
                    if 标识 not in 活映射:
                        活集相同=False
                        break
            if not 活集相同:
                continue
            观察=稳定观察(持久化绑定,持久映射,活映射)
            break
        if 观察 is None:
            raise 会话持久化失败('会话检索的持久观察重试一次后仍未稳定')

        # 持久和活各自算出要写要删的；持久化服务换了身份也算变了
        持久服务=观察.持久化绑定.服务
        持久变更=[条目 for 条目 in 观察.持久会话映射.values() if 条目.已载 is not None] if 持久服务 is not None else []
        持久删除=[行 for 行 in 持久行列表 if 行['id'] not in 观察.持久会话映射] if 持久服务 is not None else []
        活变更=[
            条目 for 条目 in 观察.活会话映射.values()
            if (
                条目.会话头['id'] not in 活按id
                or 活按id[条目.会话头['id']]['fingerprint']!=条目.指纹
                or 活按id[条目.会话头['id']]['persisted']!=(1 if 条目.会话头['id'] in 观察.持久会话映射 else 0)
            )
        ]
        活删除=[行 for 行 in 活行列表 if 行['id'] not in 观察.活会话映射]
        指针变更=(引擎._上次持久化身份 is not None
            and 引擎._上次持久化身份 is not 观察.持久化绑定.身份)
        有写入=bool(持久变更 or 持久删除 or 活变更 or 活删除)
        下一主世代=索引对账工具.要求库(引擎).execute('SELECT global_generation FROM search_state WHERE singleton = 1').fetchone()['global_generation']
        下一本地世代=引擎._本地世代
        if 持久变更 or 持久删除:
            下一主世代+=1
        活替换=[]
        for 条目 in 活变更:
            下一本地世代=max(下一本地世代,下一主世代)+1
            活替换.append(活替换批次(条目,下一本地世代,条目.会话头['id'] in 观察.持久会话映射))
        if 有写入:
            try:
                库.execute('BEGIN IMMEDIATE')
                for 行 in 持久删除:
                    索引对账工具.删除会话(引擎,'persisted',行['id'])
                for 条目 in 持久变更:
                    # 先删旧行再插入，避免同一会话留下两套文档
                    索引对账工具.删除会话(引擎,'persisted',条目.已载.会话头['id'])
                    库.execute('''
        INSERT INTO persisted_sessions
          (id, version, created_at, cwd, parent_session, seed_length, delegation_depth, agent_preset, revision, generation)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''',(*索引对账工具.头绑定(条目.已载.会话头,条目.已载.继承事件数),条目.修订,下一主世代))
                    索引对账工具.写入文档(引擎,'persisted_docs',条目.已载.搜索文档)
                if 持久变更 or 持久删除:
                    库.execute('UPDATE search_state SET global_generation = ? WHERE singleton = 1',(下一主世代,))
                for 行 in 活删除:
                    索引对账工具.删除会话(引擎,'live',行['id'])
                for 批次 in 活替换:
                    # 先删旧行再插入，避免同一会话留下两套文档
                    索引对账工具.删除会话(引擎,'live',批次.条目.会话头['id'])
                    库.execute('''
        INSERT INTO temp.live_sessions
          (id, version, created_at, cwd, parent_session, seed_length, delegation_depth, agent_preset, fingerprint, persisted, generation)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''',(*索引对账工具.头绑定(批次.条目.会话头,批次.条目.继承事件数),批次.条目.指纹,1 if 批次.已持久 else 0,批次.世代))
                    索引对账工具.写入文档(引擎,'temp.live_docs',批次.条目.搜索文档)
                库.execute('COMMIT')
            except BaseException as 错误:
                try:
                    库.execute('ROLLBACK')
                except BaseException:
                    # 回滚再失败就留下原来的对账错误
                    pass
                raise 会话查询索引失败(
                    f'会话检索对账失败: {检索数据工具.错误详情(错误)}',
                    原因=错误,
                )

        # 写过索引或换过持久化服务时抬内存世代，并记住这次的身份
        if 有写入 or 指针变更:
            引擎._全局世代+=1
        if 指针变更:
            引擎._持久化纪元+=1
        引擎._本地世代=下一本地世代
        引擎._上次持久化身份=观察.持久化绑定.身份
        return 观察.持久化绑定

