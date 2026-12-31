'配置档补丁编辑。配置档是可安装插件的工作目录；这里只改该目录里活动条目的 config 覆盖'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os
lazy from ...依赖.cordis import 服务,纤程状态
lazy from ...依赖.工具 import 深入比较
lazy from ...依赖.include import 读取配置,写出配置
lazy from ...依赖.loader import 是否表达式节点,表达式键
lazy from ...启动.app启动 import 组合条目,加载配置目录,读取配置档补丁,协调配置档补丁
lazy from ...工具.原子写入 import 写锁工具,原子替换工具
lazy from ...模型后端.llm import 调用配置工具
lazy from . import 异常
lazy from .异常 import 配置编辑错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['包名','配置编辑器']

包名='@deepseek-ai/dsh-boot-config-editor'

class 配置行工具:
    '配置行表的展开'
    @staticmethod
    def 展平(配置行表:list)->list:
        '展开嵌套 Include 组。行是 dict'
        结果=[]
        for 配置行 in 配置行表:
            结果.append(配置行)
            if 配置行.get('group') and isinstance(配置行.get('config'),list):
                结果.extend(配置行工具.展平(配置行['config']))
        return 结果

class 配置编辑器(服务):
    '配置档拥有的插件配置编辑'
    依赖=['加载器','profileContext']
    可选依赖=['hmr']#有热更新就串行到它的独占队列；没有就直接写

    def __init__(自身,拥有上下文:上下文):
        '登记 configEditor'
        super().__init__(拥有上下文,'configEditor')
        自身._拥有=拥有上下文

    @property
    def 补丁路径(自身)->str:
        '本服务编辑的配置档补丁路径'
        return 自身._拥有.profileContext['patchPath']

    def 条目(自身)->list:
        '带唯一补丁 id 的活动条目'
        候选=[]
        for 插件配置对象 in 自身._拥有.加载器.列出插件配置():
            拥有=插件配置对象.父组.所属树.所属上下文.纤程.插件配置
            if 拥有 is None or 拥有.选项.get('id')!='include':
                continue
            候选.append(插件配置对象)
        计数={}
        for 候选项 in 候选:
            标识=候选项.选项['id']
            计数[标识]=计数.get(标识,0)+1
        return [候选项 for 候选项 in 候选 if 计数[候选项.选项['id']]==1]

    def 配置面(自身)->list:
        '活动条目的继承层与显式覆盖'
        配置档=自身._拥有.profileContext
        加载结果=加载配置目录('dsh',配置档['dir'],配置档['installAnchor'])
        结果=[]
        for 插件配置对象 in 自身.条目():
            覆盖={}
            for 补丁行 in reversed(加载结果['patches']):
                if 补丁行.get('id')==插件配置对象.选项['id'] and 'config' in 补丁行:
                    覆盖=调用配置工具.结构化克隆(补丁行['config'])
                    break
            结果.append({
                'entry':插件配置对象,
                'inherited':自身._继承(插件配置对象,加载结果),
                'override':覆盖,
            })
        return 结果

    def _继承(自身,插件配置对象:object,加载结果:dict)->dict:
        '去掉本 id 的 config 后组合得到的继承值'
        补丁=[]
        for 补丁行 in 加载结果['patches']:
            if 补丁行.get('id')!=插件配置对象.选项['id'] or 'insert' in 补丁行:
                补丁.append(补丁行)
                continue
            其余=dict(补丁行)
            其余.pop('config',None)
            补丁.append(其余)
        配置层补丁表=[配置层['patches'] for 配置层 in 加载结果['layers']]
        配置层补丁表.append(补丁)
        命中=None
        for 配置行 in 配置行工具.展平(组合条目(配置层补丁表)):
            if 配置行.get('id')==插件配置对象.选项['id']:
                命中=配置行
                break
        return 调用配置工具.结构化克隆(命中['config'] if 命中 is not None and 'config' in 命中 else {})

    def 编辑(自身,插件配置对象:object,变更:可调用):
        '校验、落盘并协调下一份配置'
        def 执行编辑()->object:
            '持锁编辑'
            路径=自身.补丁路径
            配置档=自身._拥有.profileContext
            def 锁内():
                '单次写事务'
                #写之前确认条目仍在；协调旧补丁后若条目被换掉就拒绝。
                if 插件配置对象 not in 自身.条目() or 插件配置对象.纤程 is None:
                    raise 配置编辑错误('配置条目已不可用')
                先前补丁=读取配置档补丁('dsh',配置档)
                协调配置档补丁(自身._拥有.根,先前补丁,'dsh')
                if 插件配置对象 not in 自身.条目():
                    raise 配置编辑错误('重载期间配置条目已更换')
                当前=调用配置工具.结构化克隆(插件配置对象.选项['config'] if 'config' in 插件配置对象.选项 else {})
                继承=自身._继承(插件配置对象,加载配置目录('dsh',配置档['dir'],配置档['installAnchor']))
                下一份=变更(当前,继承)
                纤程=插件配置对象.纤程
                if 纤程.状态!=纤程状态.已激活:
                    raise 配置编辑错误('配置插件已不再活动')
                #解析配置只走拦截链和模式校验，不发布也不改运行实例。
                纤程.解析配置(下一份)

                #读入补丁序列，从后往前找同一 id、非 insert、name 相符的那一行。
                try:
                    文件=open(路径,'r',encoding='utf-8')
                    try:
                        先前=文件.read()
                    finally:
                        文件.close()
                except FileNotFoundError:
                    先前='[]\n'
                文档=读取配置(先前,路径)
                if 文档 is None:
                    文档=[]
                if not isinstance(文档,list):
                    raise 配置编辑错误('配置档补丁必须是序列')
                序号=-1
                for 下标 in range(len(文档)-1,-1,-1):
                    补丁项=文档[下标]
                    if not isinstance(补丁项,dict):
                        continue
                    if 补丁项.get('id')!=插件配置对象.选项['id'] or 'insert' in 补丁项:
                        continue
                    if 'name' in 补丁项 and 补丁项.get('name')!=插件配置对象.选项.get('name'):
                        continue
                    序号=下标
                    break

                #与继承相同就去掉 config；否则改已有行或另起一行。
                if 深入比较(下一份,继承):
                    下标=len(文档)-1
                    while 下标>=0:
                        补丁行=文档[下标]
                        if isinstance(补丁行,dict) and 补丁行.get('id')==插件配置对象.选项['id'] and 'insert' not in 补丁行:
                            补丁行.pop('config',None)
                            仅身份=('id' in 补丁行)+('name' in 补丁行)
                            if len(补丁行)==仅身份:
                                文档.pop(下标)
                        下标-=1
                elif 序号<0:
                    文档.append({
                        'id':插件配置对象.选项['id'],
                        'name':插件配置对象.选项.get('name'),
                        'config':下一份,
                    })
                else:
                    文档[序号]['config']=下一份

                #组合结果必须等于下一份才落盘；协调失败则写回先前内容。
                写出=写出配置(文档,路径)
                加载结果=加载配置目录('dsh',配置档['dir'],配置档['installAnchor'])
                读入=读取配置(写出,路径)
                if 读入 is None:
                    读入=[]
                补丁=读取配置档补丁('dsh',配置档,{**加载结果,'patches':读入})
                生效=None
                for 配置行 in 配置行工具.展平(组合条目([补丁])):
                    if 配置行.get('id')==插件配置对象.选项['id']:
                        生效=配置行
                        break
                生效配置=生效['config'] if 生效 is not None and 'config' in 生效 else {}
                if not 深入比较(生效配置,下一份):
                    raise 配置编辑错误(f'配置 "{插件配置对象.选项["id"]}" 被主目录补丁或命令行覆盖层覆盖')
                原子替换工具.原子写文件(路径,写出)
                try:
                    协调配置档补丁(自身._拥有.根,补丁,'dsh',[插件配置对象.选项['id']])
                except Exception as 错误:
                    原子替换工具.原子写文件(路径,先前)
                    协调配置档补丁(自身._拥有.根,先前补丁,'dsh')
                    raise 错误
            return 写锁工具.带文件锁(os.path.join(配置档['dir'],'pyproject.toml'),锁内)
        热更新服务=自身._拥有.获取服务('hmr',False)
        if 热更新服务 is None:
            执行编辑()
        else:
            热更新服务.独占执行(执行编辑)

default=配置编辑器
