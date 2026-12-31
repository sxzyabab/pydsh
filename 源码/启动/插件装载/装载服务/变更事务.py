'配置档装载的变更事务：启停、安装、取消与移除'
from __future__ import annotations
lazy import threading
lazy from ...app启动 import 读取配置清单,解析组合包目录,加载覆盖补丁
lazy from ..安装流程.安装规格 import 安装规格
lazy from ..注册表与操作.注册表 import 注册表计划工具,归因失败工具
lazy from ..注册表与操作.操作 import 组合包清单工具,注册表参数工具
lazy from ..异常 import 装载失败,非法安装规格错误,注册表错误
lazy from ....依赖.include import 读取配置,写出配置
lazy from ....工具.原子写入 import 原子替换工具
lazy from ...app启动 import 加载可选补丁

__all__=['注册表规格工具']

class 注册表规格工具:
    '注册表询问用的安装规格'
    @staticmethod
    def 准备注册表规格(规格:str)->安装规格:
        '解析失败的规格按注册表名交给归因'
        try:
            return 规格 >> 安装规格
        except 非法安装规格错误:
            return 安装规格('registry',规格,名称=规格,带名称=True)

class _变更事务:
    '装载服务的配置档变更事务：启停、安装、取消与移除'

    def 设置插件启用(自身,标识:object,启用:bool)->dict:
        '持久化插件条目启停并在现场配置档上应用'
        def 作业(结果:dict)->object:
            '变更体'
            def 操作()->str|None:
                '执行配置事务体'
                插件行=None
                for 插件项 in 自身.列出插件():
                    if 插件项['entryId']==标识:
                        插件行=插件项
                        break
                if 插件行 is None:
                    raise 装载失败('unknown-plugin')
                if 'readOnlyReason' in 插件行 and 插件行['readOnlyReason'] is not None:
                    raise 装载失败(插件行['readOnlyReason'])
                文件名=自身.配置档['patchPath']
                编号=插件行['patchId']
                模块名=插件行['moduleName']
                try:
                    文件=open(文件名,'r',encoding='utf-8')
                    try:
                        文本=文件.read()
                    finally:
                        文件.close()
                except OSError as 错误:
                    if getattr(错误,'errno',None)!=2:
                        raise
                    文本='[]\n'
                文档=读取配置(文本,文件名)
                if not isinstance(文档,list):
                    raise 注册表错误('配置档补丁必须是序列')
                加载可选补丁('pydsh',文件名)
                目标下标=None
                for 下标 in range(len(文档)-1,-1,-1):
                    补丁项=文档[下标]
                    if not isinstance(补丁项,dict):
                        continue
                    if 补丁项.get('id')!=编号:
                        continue
                    if 'insert' in 补丁项:
                        continue
                    期望名=补丁项.get('name')
                    if 期望名 and 期望名!=模块名:
                        continue
                    目标下标=下标
                    break
                if 目标下标 is not None:
                    if 文档[目标下标].get('disabled')==(not 启用):
                        pass
                    else:
                        文档[目标下标]['disabled']=not 启用
                        写出=写出配置(文档,文件名)
                        原子替换工具.原子写文件(文件名,写出 if 写出.endswith('\n') else 写出+'\n')
                else:
                    文档.append({'id':编号,'disabled':not 启用})
                    写出=写出配置(文档,文件名)
                    原子替换工具.原子写文件(文件名,写出 if 写出.endswith('\n') else 写出+'\n')
                结果['warnings']=自身.重载配置档([插件行['patchId']] if 启用 else [])
                当前=None
                for 插件项 in 自身.列出插件():
                    if 插件项['entryId']==标识:
                        当前=插件项
                        break
                if 当前 is not None and 当前.get('enabled')!=启用 and getattr(自身.拥有上下文,'hmr',None) is not None:
                    return 'overridden'
                return None#默认应用态
            return 自身.执行配置事务(操作)#经 HMR 串行
        return 自身.执行装载变更(作业,{'stage':'enable','target':标识,'enabled':启用},'plugin')

    def 设置组合包启用(自身,名称:str,启用:bool)->dict:
        '选择或去掉组合包层，保留已装依赖'
        def 作业(结果:dict)->object:
            '变更体'
            def 操作():
                '执行配置事务体'
                自身.选择组合包(名称,启用)
                if 启用:
                    自身.刷新包()#最新世代
                结果['warnings']=自身.重载配置档([配置行.get('id') for 配置行 in 自身.读取组合包行(名称)] if 启用 else [])
                if (not 启用) and getattr(自身.拥有上下文,'hmr',None) is not None:
                    自身.刷新包()
            return 自身.执行配置事务(操作)#经 HMR 串行
        return 自身.执行装载变更(作业,{'stage':'enable','target':名称,'enabled':启用},'bundle')

    def 安装组合包(自身,规格:str,选项:dict|None=None)->dict:
        '用与 pydsh plugin 相同的 pip 路径安装包；失败或取消恢复 pyproject.toml'
        if 选项 is None:
            选项={}
        请求标识=选项.get('requestId')
        控制={'phase':'installing','settled':threading.Event()}
        if 请求标识 is not None:
            自身.安装控制表[请求标识]=控制
        def 通告(阶段:str,尝试:dict|None=None):
            '通告安装阶段'
            if 请求标识 is not None:
                事件={'requestId':请求标识,'phase':阶段}
                if 尝试 is not None:
                    事件['attempt']=尝试
                自身.拥有上下文.广播('plugin-manager/install-state',事件)
        def 作业(结果:dict)->object:
            '安装变更体'
            #空规格或横线开头直接拒绝
            if 规格.strip()=='' or 规格.startswith('-'):
                raise 装载失败('invalid-spec')
            文件=自身.读取恢复文件()
            之前=读取配置清单('pydsh',自身.配置档['dir']).依赖
            名称=None
            版本=None
            try:
                #按计划逐个 pip install；第二次起先恢复快照。包自己拒绝、被本服务终止，或落点不是注册表时停
                结果['registries']=[]
                计划=注册表计划工具.注册表计划(选项.get('registry'),自身.列出注册表())
                运行=None
                for 序号,注册表 in enumerate(计划):
                    if 序号>0:
                        自身.恢复文件(文件)
                    结果['registries'].append(注册表)
                    通告('installing',{'registry':注册表,'index':序号+1,'total':len(计划)})
                    参数=['install',规格]
                    参数.extend(注册表参数工具.注册表参数(注册表))
                    运行=自身.运行包管理(参数,None,请求标识)
                    结果['packageResult']=运行
                    if 运行.get('exitCode')==0 and 运行.get('timedOut') is not True:
                        break
                    if 运行.get('kind') is None:
                        break
                    结果.pop('failedAt',None)
                    if 运行.get('timedOut') is True:
                        break
                    失败点=归因失败工具.归因失败(运行['kind'],运行.get('output') or '',注册表规格工具.准备注册表规格(规格))
                    if 失败点!='other':
                        结果['failedAt']=失败点
                    if 失败点!='registry' or 序号==len(计划)-1:
                        break
                #没有成功退出就带输出失败；依赖没变时按规格猜包名
                if 运行 is None:
                    raise 注册表错误('没有询问任何索引源')
                成功=运行.get('exitCode')==0 and 运行.get('timedOut') is not True
                if 成功:
                    结果.pop('failedAt',None)
                if not 成功:
                    raise 注册表错误(运行.get('output') or '')
                之后=读取配置清单('pydsh',自身.配置档['dir']).依赖
                变化包名=[包名 for 包名 in 之后.keys() if 之前.get(包名)!=之后[包名]]
                if len(变化包名)==0:
                    解析=注册表规格工具.准备注册表规格(规格)
                    本地名=None
                    if 解析.种类=='path':
                        本地名=自身.读本地包名(解析.路径)
                    变化包名=[包名 for 包名 in 之后.keys() if 包名==本地名 or 规格==包名 or 规格.startswith(包名)]
                if len(变化包名)!=1:
                    raise 装载失败('ambiguous-install')
                #恰好一个变化名时确认它是组合包，并加载补丁
                名称=变化包名[0]
                目录=解析组合包目录('pydsh',名称,自身.配置档['installAnchor'],自身.配置档['dir'])
                清单=组合包清单工具.组合包清单(名称,自身.配置档['dir'],自身.配置档['installAnchor'])
                if not isinstance(清单,dict) or not isinstance(清单.get('patch'),str):
                    raise 装载失败('not-bundle')
                加载覆盖补丁('pydsh',os.path.join(目录,清单['patch']))
                版本=自身.读已装版本(名称)
            except Exception as 错误:
                #任何失败都先把清单放回再抛
                自身.恢复文件(文件)
                raise 错误
            #快照已保住后进入应用，选入和重载交给配置事务
            控制['phase']='applying'
            通告('applying')
            结果['bundle']=名称
            if 版本 is not None:
                结果['version']=版本
            结果['target']=名称
            def 启用操作()->str|None:
                '选入并重载'
                if 选项.get('enabled') is not False:#默认启用
                    自身.选择组合包(名称,True)
                if 名称 in 之前:
                    return 'restart-required'
                自身.刷新包()#最新世代
                if 选项.get('enabled') is not False:
                    结果['warnings']=自身.重载配置档()
                return None
            return 自身.执行配置事务(启用操作)
        try:
            return 自身.执行装载变更(作业,{'stage':'install','target':规格,'enabled':选项.get('enabled') is not False},'install')
        finally:
            控制['settled'].set()
            if 请求标识 is not None:
                自身.安装控制表.pop(请求标识,None)

    @staticmethod
    def 读本地包名(目录:str)->str|None:
        '本地目录 pyproject.toml 里的发行名'
        import tomllib
        路径=os.path.join(目录,'pyproject.toml')
        try:
            文件=open(路径,'rb')
            try:
                解析=tomllib.loads(文件.read().decode('utf-8'))
            finally:
                文件.close()
        except (OSError,UnicodeDecodeError,tomllib.TOMLDecodeError):
            return None
        项目=解析.get('project')
        名称=项目.get('name') if isinstance(项目,dict) else None
        return 名称 if isinstance(名称,str) and 名称.strip()!='' else None

    @staticmethod
    def 读已装版本(名称:str)->str|None:
        '配置档 venv 里该发行版的版本'
        import importlib.metadata as 元数据
        try:
            return 元数据.version(名称)
        except 元数据.PackageNotFoundError:
            return None

    def 取消安装(自身,请求标识:object)->dict:
        '停止本服务拥有的安装并等到文件恢复'
        if 请求标识 not in 自身.安装控制表:
            return {'status':'not-running'}
        控制=自身.安装控制表[请求标识]
        if 控制['phase']=='applying':
            return {'status':'too-late'}
        自身.拥有上下文.广播('plugin-manager/install-state',{'requestId':请求标识,'phase':'cancelling'})
        控制['settled'].wait()
        return {'status':'cancelled'}

    def 移除组合包(自身,名称:str)->dict:
        '经 pip 的卸载路径卸载并移除配置档拥有的组合包依赖'
        def 作业(结果:dict)->object:
            '移除变更体'
            def 操作()->bool:
                '执行配置事务体'
                组合=None
                for 组合项 in 自身.列出组合包():
                    if 组合项['name']==名称:
                        组合=组合项
                        break
                if 组合 is None or not 组合.get('removable'):
                    raise 装载失败('not-removable')
                if getattr(自身.拥有上下文,'hmr',None) is None:
                    启动中=名称 in list(自身.配置档.get('startedBundles') or [])
                    活着=False
                    for 贡献行 in 自身.读取组合包行(名称):
                        for 配置 in 自身.ctx.loader.列出插件配置():
                            if 配置.选项.get('id')==贡献行.get('id') and 配置.纤程 is not None:
                                活着=True
                    if 启动中 or 活着:
                        raise 装载失败('stop-profile')
                贡献=自身.读取组合包行(名称) if 'error' not in 组合 or 组合.get('error') is None else []
                if 组合.get('enabled'):
                    自身.选择组合包(名称,False)
                    结果['warnings']=自身.重载配置档()
                for 配置 in 自身.ctx.loader.列出插件配置():
                    if 配置.纤程 is not None and getattr(配置.纤程,'编号',None) is not None:
                        for 贡献行 in 贡献:
                            if 贡献行.get('id')==配置.选项.get('id') and 贡献行.get('name')==配置.选项.get('name'):
                                raise 装载失败('bundle-in-use')
                return bool(组合.get('installed'))#是否还要 pip uninstall
            已装=自身.执行配置事务(操作)#先卸运行时
            if not 已装:#只取消选择
                return
            结果['packageResult']=自身.运行包管理(['uninstall','-y',名称])
            if 结果['packageResult'].get('exitCode')!=0 or 结果['packageResult'].get('timedOut') is True:
                raise 注册表错误(结果['packageResult'].get('output') or '')
            自身.执行配置事务(lambda:自身.刷新包())
        return 自身.执行装载变更(作业,{'stage':'remove','target':名称},'remove')
