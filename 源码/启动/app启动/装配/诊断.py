'启动诊断：未激活条目、必需条目审计与致命失败处理器'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import sys,threading
lazy from ....依赖.cordis import 纤程状态
lazy from ..异常 import 启动错误
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=[
    '启动包含表','组装拒绝计数','大声失败拆除超时毫秒','必需启动条目标识',
    '保留组装拒绝计数','释放组装拒绝计数','安装大声失败','格式化激活错误',
    '未激活条目','失败细节','未激活诊断','激活诊断','启动诊断',
    '审计启动条目','断言条目已加载','断言条目已激活',
]

启动包含表={}
组装拒绝计数={}
大声失败拆除超时毫秒=2000
纤程等待=纤程状态.等待
纤程激活=纤程状态.已激活
必需启动条目标识=set([
    #一棵树启动完成不要求浏览器连接和网页服务器
    #modules：该标识属于 Node 侧浏览器模块分发包，Python 版无对应插件
    'agent-loop','headless-runner','acp',
])

def 保留组装拒绝计数(原因:object):
    '计数加一'
    if 原因 not in 组装拒绝计数:
        组装拒绝计数[原因]=1
    else:
        组装拒绝计数[原因]=组装拒绝计数[原因]+1

def 释放组装拒绝计数(原因:object):
    '计数减一'
    if 原因 not in 组装拒绝计数:
        return
    计数=组装拒绝计数[原因]
    if 计数==1:
        del 组装拒绝计数[原因]
    else:
        组装拒绝计数[原因]=计数-1

def 安装大声失败(二进制名:str,进程:object=None,拆除:可调用|None=None)->可调用:
    '把迟到的未处理插件初始化拒绝变成带标签诊断并 exit(1)。进程是 sys 模块'
    if 进程 is None:
        进程=sys
    退出中=False
    def 处理器(错误类型:object,错误:object,回溯:object):
        '致命失败处理器'
        nonlocal 退出中
        if 错误 in 组装拒绝计数:
            return
        if 退出中:
            return
        退出中=True
        文本=f'{二进制名}: 致命加载失败: {错误}\n'
        进程.stderr.write(文本)
        if 拆除 is None:
            进程.exit(1)
            return
        def 后台拆除():
            '等拆除或超时'
            完成=threading.Event()
            def 执行拆除():
                '执行拆除'
                try:
                    拆除()
                except Exception as 拆除错误:#拆除抛错形态未钉死
                    print(f'{二进制名}: 致命加载失败之后拆除失败：{拆除错误}',file=进程.stderr)#即将退出，失败也必须留痕
                finally:
                    完成.set()
            threading.Thread(target=执行拆除,daemon=True).start()
            完成.wait()
            进程.exit(1)
        threading.Thread(target=后台拆除,daemon=True).start()
    def 空卸载():
        'Python 无 unhandledRejection；保留 API 形状'
        return
    return 空卸载

def 格式化激活错误(错误:object)->str:
    '展开插件栈、嵌套原因与聚合成员一次'
    细节=[]
    见过的异常=set()
    def 访问(值:object):
        '递归展开'
        if not isinstance(值,Exception):
            细节.append(str(值))
            return
        if 值 in 见过的异常:
            return
        见过的异常.add(值)
        细节.append(str(值))
        if 值.__cause__ is not None:
            访问(值.__cause__)
        if hasattr(值,'exceptions'):
            for 成员 in 值.exceptions:
                访问(成员)
    访问(错误)
    return '\n'.join(细节)

def 未激活条目(上下文:上下文)->list:
    '收集加载失败与禁用表达式错误'
    #先收禁用表达式失败、导入失败和未激活纤程。
    失败=[]
    拒绝原因=[]
    for 条目 in 上下文.加载器.列出插件配置():
        try:
            if 条目.已禁用:
                continue
        except Exception as 错误:#禁用表达式失败
            失败.append({'entry':条目,'outcome':{'kind':'failed','error':错误,'phase':'disabled expression failed'}})
            continue
        纤程=条目.纤程
        if 纤程 is None:
            失败.append({'entry':条目,'outcome':{'kind':'failed','error':'failed to import'}})
            continue
        状态=纤程.状态
        if 状态==纤程激活:
            continue
        if 状态==纤程状态.失败:
            try:
                纤程.等待()
            except Exception as 错误:
                拒绝原因.append(错误)
                失败.append({'entry':条目,'outcome':{'kind':'failed','error':错误}})
            continue
        if 状态==纤程等待:
            缺失=[]
            for 服务名 in 纤程.依赖表:
                if 纤程.所属上下文.获取服务(服务名,False) is None:
                    缺失.append(服务名)
            失败.append({'entry':条目,'outcome':{'kind':'pending','missing':缺失}})
        else:
            失败.append({'entry':条目,'outcome':{'kind':'failed','error':f'纤程状态 {状态}'}})
    #同步路径上先占住拒绝计数，收完再放开。
    if len(拒绝原因)>0:
        for 原因 in 拒绝原因:
            保留组装拒绝计数(原因)
        try:
            pass#同步路径已收住原因
        finally:
            for 原因 in 拒绝原因:
                释放组装拒绝计数(原因)
    return 失败

def 失败细节(结果:dict)->str:
    '渲染一条失败插件的原错误与激活阶段'
    阶段=结果['phase'] if 'phase' in 结果 else None
    前缀='' if 阶段 is None else 阶段+': '
    return 前缀+格式化激活错误(结果['error'])

def 未激活诊断(项:dict)->str:
    '重载比较与可选警告用的稳定按条目文本'
    条目=项['entry']
    结果=项['outcome']
    if 结果['kind']=='failed':
        细节='启动失败：'+失败细节(结果)
    else:
        缺失=结果['missing']
        列出=', '.join(缺失) if len(缺失)>0 else '未知'
        细节='挂起，缺少服务：'+列出+'（相关功能不可用）'
    选项=条目.选项
    return f'{选项["id"] if "id" in 选项 else None} ({选项["name"] if "name" in 选项 else None}): {细节}'

def 激活诊断(二进制名:str,失败列表:list)->str:
    '渲染可选条目未激活：失败与挂起两段，每段标明相关功能不可用'
    诊断行=[f'{二进制名}: 警告: {len(失败列表)} 个插件未激活，下列功能不可用']
    失败条目=[失败项 for 失败项 in 失败列表 if 失败项['outcome']['kind']=='failed']
    挂起=[失败项 for 失败项 in 失败列表 if 失败项['outcome']['kind']=='pending']
    if len(失败条目)>0:
        诊断行.append('')
        诊断行.append(f'失败 {len(失败条目)} 个（启动即抛错，相关功能不可用）：')
        for 失败项 in 失败条目:
            诊断行.append('  '+未激活诊断(失败项))
    if len(挂起)>0:
        诊断行.append('')
        诊断行.append(f'挂起 {len(挂起)} 个（等待的服务全树没有提供方，相关功能不可用）：')
        for 挂起项 in 挂起:
            诊断行.append('  '+未激活诊断(挂起项))
    return '\n'.join(诊断行)+'\n'

def 启动诊断(二进制名:str,失败列表:list,必需集合:set)->str:
    '分组启动失败与待服务，并标出每条必需条目'
    诊断行=[f'{二进制名}: 启动失败：{len(必需集合)} 个必需插件未激活']
    失败条目=[{'entry':失败项['entry'],'outcome':失败项['outcome']} for 失败项 in 失败列表 if 失败项['outcome']['kind']=='failed']
    挂起=[{'entry':失败项['entry'],'outcome':失败项['outcome']} for 失败项 in 失败列表 if 失败项['outcome']['kind']=='pending']
    挂起.sort(key=lambda 项:0 if 项['entry'] in 必需集合 else 1)
    def 标签(条目:object)->str:
        '带必需标记的标签'
        选项=条目.选项
        标识=str(选项['id'] if 'id' in 选项 else None)
        return 标识+(' (必需)' if 条目 in 必需集合 else '')
    if len(失败条目)>0:
        诊断行.append('')
        诊断行.append(f'启动失败 ({len(失败条目)} 个，相关功能不可用)：')
        for 失败项 in 失败条目:
            条目=失败项['entry']
            选项=条目.选项
            诊断行.append('  '+标签(条目))
            诊断行.append(f'    包名：{选项["name"] if "name" in 选项 else None}')
            for 细行 in 失败细节(失败项['outcome']).split('\n'):
                诊断行.append('    '+细行)
    if len(挂起)>0:
        宽=max([len('插件')]+[len(标签(挂起项['entry'])) for 挂起项 in 挂起])+2
        诊断行.append('')
        诊断行.append(f'等待服务 ({len(挂起)} 个，服务没有提供方，相关功能不可用)：')
        诊断行.append('  '+'插件'.ljust(宽)+'缺少的服务')
        for 挂起项 in 挂起:
            缺失=挂起项['outcome']['missing']
            列出=', '.join(缺失) if len(缺失)>0 else '未知'
            诊断行.append('  '+标签(挂起项['entry']).ljust(宽)+列出)
    return '\n'.join(诊断行)

def 审计启动条目(上下文:上下文,二进制名:str,警告:可调用|None=None):
    '对已结算 Loader 树应用 DSH 启动政策'
    if 警告 is None:
        def 写警告(警告行:str):
            '写标准错误'
            sys.stderr.write(警告行)
        警告=写警告
    失败=未激活条目(上下文)
    根包含=启动包含表.get(id(上下文))
    必需集合=set()
    for 失败项 in 失败:
        条目=失败项['entry']
        选项=条目.选项
        标识=选项['id'] if 'id' in 选项 else None
        if 条目 is 根包含 or 标识 in 必需启动条目标识:
            必需集合.add(条目)
    if len(必需集合)>0:
        条目表=[]
        for 失败项 in 失败:
            条目=失败项['entry']
            选项=条目.选项
            条目表.append({
                'id':选项['id'] if 'id' in 选项 else None,
                'module':选项['name'] if 'name' in 选项 else None,
                'required':条目 in 必需集合,
                'fiberState':条目.纤程.状态 if 条目.纤程 is not None else None,
                'outcome':失败项['outcome'],
            })
        raise 启动错误(启动诊断(二进制名,失败,必需集合),条目表)
    if len(失败)>0:
        警告(激活诊断(二进制名,失败))

def 断言条目已加载(上下文:上下文,二进制名:str):
    '树结算之后，拒绝没有 fiber 的启用条目'
    失败=[]
    for 条目 in 上下文.加载器.列出插件配置():
        if 条目.纤程 is None and not 条目.已禁用:
            选项=条目.选项
            失败.append(选项['name'] if 'name' in 选项 else None)
    if len(失败)>0:
        raise 启动错误(二进制名+'：插件加载失败：'+', '.join(str(插件名) for 插件名 in 失败)+'；Cordis 启动失败，因为这些插件无法解析（见上方记录的错误）')

def 断言条目已激活(上下文:上下文,二进制名:str):
    '启用条目失败或仍未激活时拒绝'
    #先拒绝没加载的，再按失败、等待、其他状态收集。
    断言条目已加载(上下文,二进制名)
    失败行=[]
    拒绝原因=[]
    for 条目 in 上下文.加载器.列出插件配置():
        纤程=条目.纤程
        if 纤程 is None or 条目.已禁用:
            continue
        状态=纤程.状态
        if 状态==纤程激活:
            continue
        选项=条目.选项
        插件名=选项['name'] if 'name' in 选项 else None
        if 状态==纤程状态.失败:
            try:
                纤程.等待()
            except Exception as 错误:#插件启动失败形态未钉死
                拒绝原因.append(错误)
                失败行.append(f'{插件名}: {错误}')
            continue
        if 状态==纤程等待:
            缺失=[]
            for 服务名 in 纤程.依赖表:
                if 纤程.所属上下文.获取服务(服务名,False) is None:
                    缺失.append(服务名)
            列出=', '.join(缺失) if len(缺失)>0 else '未知'
            失败行.append(f'{插件名}: 挂起 (等待服务: {列出})')
        else:
            失败行.append(f'{插件名}: 纤程状态 {状态}')
    #同步路径上先占住拒绝计数，收完再放开。
    if len(失败行)>0:
        for 原因 in 拒绝原因:
            保留组装拒绝计数(原因)
        try:
            pass#Python 无 setImmediate；同步路径已收住原因
        finally:
            for 原因 in 拒绝原因:
                释放组装拒绝计数(原因)
        raise 启动错误(f'{二进制名}: {len(失败行)} 个条目未能激活\n' + '\n'.join(失败行))
