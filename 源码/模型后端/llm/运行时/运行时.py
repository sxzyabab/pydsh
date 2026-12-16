'语言模型运行时服务：适配器注册表与可拦截的流式调用入口'
import math#有限数
from dataclasses import dataclass as 数据类
from ....依赖.cordis import 服务
from ....依赖.工具 import 获取内部数据#读事件总线内部成员
from ..异常 import 语言模型错误,无适配器,不变量错误
from ..契约.调用配置 import 调用配置相等,请求来源键,结构化克隆
from ..契约.内容 import (
    内容含图片,
    内容含文件,
    投影文件为文本,
    投影工具更新,
    投影图片为仅文本,
    文件句柄文案,
)
from ..契约.消息 import 冻结消息
from ..契约.类型 import 已解析模型信息,模型上下文,模型推理信息,推理力度信息
from .适配器 import 适配器注册句柄,目录注册句柄
from .适配器失败 import 适配器失败块
from .重试政策 import 解析重试政策

__all__=('语言模型运行时','大模型运行时','迭代步')#公开面

@数据类(frozen=True)
class 迭代步:
    '适配器迭代的一步：还有本步产出，或已经结束'
    结束:bool
    本步产出:object=None

@数据类(frozen=True)
class 提供方展示:
    '一条已注册路由的展示身份。列出提供方时组回 id 与 name'
    标识:str
    名称:str

@数据类(frozen=True)
class 路由注册:
    '适配器表里的一条路由。适配器、展示与重试政策只在运行时内读写'
    适配器:object
    提供方:提供方展示
    重试政策:object

@数据类(frozen=True,eq=False)
class 解析调用结果:
    '一次调用解析。模型信息是已解析对象，上下文缺席为 None'
    配置:dict
    模型信息:已解析模型信息
    上下文:模型上下文|None=None

@数据类(frozen=True,eq=False)
class 已准备流出:
    '准备调用交给本运行时流出的捕获。不交给包外'
    注册:路由注册
    配置:dict
    模型信息:已解析模型信息
    分派:object

class 语言模型运行时(服务):
    '抽象的 llm 服务：适配器注册表与可拦截的流式调用'
    def __init__(自身,ctx,配置=None):
        '以 llm 名注册服务'
        服务.__init__(自身,ctx,'llm')
        自身.适配器表={}
        自身.目录={}
        自身.发现表={}

    def 发出适配器已更新(自身):
        '通知拓扑观察者，不让一个坏监听器否决提交'
        参数=['llm/adapters-updated']
        事件总线=获取内部数据(自身.ctx,'属性链')['事件']
        监听器列表=获取内部数据(事件总线,'解析监听器')(事件总线,'emit',参数)
        不变量失败=None
        for 监听器 in 监听器列表:
            try:
                监听器()
            except Exception as 错误:#监听器契约未收窄抛出类型
                if isinstance(错误,不变量错误):
                    if 不变量失败 is None:#只保留第一个
                        不变量失败=错误
                    continue
                自身.警告适配器监听失败(错误)
        if 不变量失败 is not None:
            raise 不变量失败

    def 警告适配器监听失败(自身,错误):
        '同步与异步失败路径共用的、已收住监听器诊断'
        自身.ctx.日志.警告('llm: 一个 llm/adapters-updated 监听器失败了')
        自身.ctx.日志.警告(错误)

    def 注册适配器(自身,提供方列表,适配器):
        '为给定提供方路由注册适配器。全有或全无，随纤程拆除'
        持有=set()
        已释放=False
        def 执行体():
            '随纤程的 effect'
            if len(提供方列表)==0:
                raise 语言模型错误('适配器至少要注册一个提供方','INVALID_ADAPTER')
            自身.提交路由(持有,自身.准备路由(提供方列表,适配器,持有))
            def 拆除():
                '拆除回调'
                nonlocal 已释放
                已释放=True
                for 提供方 in list(持有):
                    自身.适配器表.pop(提供方,None)
                持有.clear()
                自身.发出适配器已更新()
            yield 拆除
        释放=自身.ctx.副作用(执行体,'llm.registerAdapter()')
        def 同步拆除():
            '丢掉 effect 返回值的同步拆除'
            释放()
        def 替换(下一批):
            '原子替换路由'
            if 已释放:
                raise 语言模型错误('已释放的适配器注册不能再替换路由','REGISTRATION_DISPOSED')
            自身.提交路由(持有,自身.准备路由(下一批,适配器,持有))
        return 适配器注册句柄(同步拆除,替换)

    def 准备路由(自身,提供方列表,适配器,持有):
        '为适配器校验一份候选路由集合，不做变更'
        见过的标识=set()
        注册列表=[]
        for 提供方 in 提供方列表:
            if len(提供方)==0:
                raise 语言模型错误('适配器的提供方名称不得为空','INVALID_ADAPTER')
            if 提供方 in 见过的标识 or (提供方 in 自身.适配器表 and 提供方 not in 持有):
                raise 语言模型错误('提供方 "'+提供方+'" 的适配器已经注册','DUPLICATE_ADAPTER')
            信息=适配器.提供方简介(提供方)
            if 'id' not in 信息 or not isinstance(信息['id'],str) or 信息['id']!=提供方 or 'name' not in 信息 or not isinstance(信息['name'],str) or len(信息['name'])==0:
                raise 语言模型错误('提供方 "'+提供方+'" 的适配器元数据必须保留 id，且名称不得为空','INVALID_ADAPTER')
            见过的标识.add(提供方)
            政策=适配器.提供方重试政策(提供方)
            if 政策 is None:
                政策=解析重试政策(None,'llm: provider "'+提供方+'" retryPolicy')
            注册列表.append(路由注册(
                适配器,
                提供方展示(信息['id'],信息['name']),
                政策,
            ))
        return 注册列表

    def 提交路由(自身,持有,注册列表):
        '在一段同步区里把本注册的路由换成已经准备好的那些'
        for 提供方 in list(持有):
            自身.适配器表.pop(提供方,None)
        持有.clear()
        for 注册 in 注册列表:
            路由=注册.提供方.标识
            自身.适配器表[路由]=注册
            持有.add(路由)
        自身.发出适配器已更新()

    def 列出提供方(自身):
        '描述已注册适配器的提供方路由'
        结果=[]
        for 注册 in 自身.适配器表.values():
            提供方=注册.提供方
            结果.append({'id':提供方.标识,'name':提供方.名称})
        return 结果

    def 注册可配置提供方(自身,条目列表):
        '声明适配器插件可通过配置激活的提供方路由'
        持有=[]
        已拆除=False
        def 提交(候选):
            '相对本注册尚未持有的一切完整校验候选集合，然后发布'
            #空字段、路径空段、批内或别人占用都拒绝，通过后整表替换
            nonlocal 持有
            拆离=[]
            本有=set()
            for 条目 in 持有:
                本有.add(条目['provider'])
            for 条目 in 候选:
                if len(条目['provider'])==0 or len(条目['displayName'])==0 or len(条目['settingsNs'])==0:
                    raise 语言模型错误('可配置提供方需要非空的 provider、displayName 与 settingsNs','INVALID_DIRECTORY')
                for 段 in 条目['settingsPath']:
                    if len(段)==0:
                        raise 语言模型错误('可配置提供方 "'+条目['provider']+'" 的 settingsPath 有空段','INVALID_DIRECTORY')
                冲突=条目['provider'] in 自身.目录 and 条目['provider'] not in 本有
                if not 冲突:
                    for 拆出的条目 in 拆离:
                        if 拆出的条目['provider']==条目['provider']:
                            冲突=True
                            break
                if 冲突:
                    raise 语言模型错误('可配置提供方 "'+条目['provider']+'" 已经声明','DUPLICATE_DIRECTORY')
                副本=dict(条目)
                副本['settingsPath']=list(条目['settingsPath'])
                拆离.append(副本)
            for 条目 in 持有:
                自身.目录.pop(条目['provider'],None)
            for 条目 in 拆离:
                自身.目录[条目['provider']]=条目
            持有=拆离
            自身.发出适配器已更新()
        def 执行体():
            '随纤程的 effect'
            if len(条目列表)==0:
                raise 语言模型错误('一次可配置提供方注册至少要声明一个提供方','INVALID_DIRECTORY')
            提交(条目列表)
            def 拆除():
                '拆除回调'
                nonlocal 已拆除,持有
                已拆除=True
                for 条目 in 持有:
                    自身.目录.pop(条目['provider'],None)
                持有=[]
                自身.发出适配器已更新()
            yield 拆除
        释放=自身.ctx.副作用(执行体,'llm.registerConfigurableProviders()')
        def 同步拆除():
            '同步拆除'
            释放()
        def 替换(下一批):
            '原子替换条目'
            if 已拆除:
                raise 语言模型错误('这次可配置提供方注册已经释放','REGISTRATION_DISPOSED')
            提交(下一批)
        return 目录注册句柄(同步拆除,替换)

    def 列出可配置提供方(自身):
        '列出每个已声明的可配置提供方，无论已注册还是休眠'
        结果=[]
        for 条目 in 自身.目录.values():
            副本=dict(条目)
            副本['settingsPath']=list(条目['settingsPath'])
            结果.append(副本)
        return 结果

    def 注册模型发现(自身,设置命名空间,发现):
        '主动为这个插件拥有的设置命名空间询问提供方端点'
        def 执行体():
            '随纤程的 effect'
            if len(设置命名空间)==0:
                raise 语言模型错误('模型发现需要非空的设置命名空间','INVALID_DISCOVERY')
            if 设置命名空间 in 自身.发现表:
                raise 语言模型错误('"'+设置命名空间+'" 的模型发现已经注册','DUPLICATE_DISCOVERY')
            自身.发现表[设置命名空间]=发现
            def 拆除():
                '撤回要约'
                自身.发现表.pop(设置命名空间,None)
            yield 拆除
        释放=自身.ctx.副作用(执行体,'llm.registerModelDiscovery()')
        def 同步拆除():
            '同步拆除'
            释放()
        return 同步拆除

    def 列出模型发现命名空间(自身):
        '列出可以询问端点的设置命名空间，让界面只在可用之处提供该动作'
        return list(自身.发现表.keys())

    def 发现模型(自身,设置命名空间,请求):
        '询问一个提供方端点它所通告的模型'
        if 设置命名空间 not in 自身.发现表:
            raise 语言模型错误('"'+设置命名空间+'" 没有已注册的模型发现','NO_DISCOVERY')
        发现=自身.发现表[设置命名空间]
        路由=请求.get('provider') or ''
        端点=请求.get('baseURL') or ''
        if len(路由)==0 and len(端点)==0:
            raise 语言模型错误('模型发现需要提供方路由或 baseURL','INVALID_DISCOVERY')
        通告=发现(请求)
        见过的标识=set()
        模型列表=[]
        for 模型 in 通告:
            标识=模型.get('id')
            if not isinstance(标识,str) or len(标识)==0 or 标识 in 见过的标识:
                continue
            见过的标识.add(标识)
            候选={'id':标识}
            if 'name' in 模型:
                候选['name']=模型['name']
            if 'contextWindow' in 模型:
                候选['contextWindow']=模型['contextWindow']
            if 'maxTokens' in 模型:
                候选['maxTokens']=模型['maxTokens']
            if 'inputModalities' in 模型:
                候选['inputModalities']=list(模型['inputModalities'])
            模型列表.append(候选)
        return 模型列表

    def 远程发现模型(自身,设置命名空间,请求):
        '一次草稿提供方探询的远程适配'
        try:#发现拒绝或失败都收成本包错误
            return 自身.发现模型(设置命名空间,请求)
        except Exception as 错误:
            消息=错误.message if isinstance(getattr(错误,'message',None),str) else str(错误)
            raise 语言模型错误(消息,'llm/model-discovery-rejected',{'cause':错误})

    def 提供方重试政策(自身,提供方):
        '解析一条提供方路由注册时捕获的重试政策'
        return 自身.获取注册(提供方).重试政策

    def 图片请求定价(自身,提供方,模型):
        '解析一条精确路由的提供方侧请求图定价；未注册或声明无时为 None'
        if 提供方 not in 自身.适配器表:
            return None
        注册=自身.适配器表[提供方]
        return 注册.适配器.图片请求定价(提供方,模型)

    def 文件请求文本(自身,引用):
        '解析某一持久文件出现处贡献给每条提供方请求的精确文本'
        return 文件句柄文案(引用,自身._文件读取路径(引用))

    def _文件读取路径(自身,引用):
        '经已挂载附件与文件系统提供方解析执行世界读路径'
        try:#附件可能抛畸形引用
            附件=自身.ctx.获取服务('attachments')
            if 附件 is None:
                return None
            宿主路径=附件.文件宿主路径(引用) if hasattr(附件,'文件宿主路径') else None
        except Exception:#畸形引用
            return None
        if 宿主路径 is None:
            return None
        文件系统=自身.ctx.获取服务('fs')
        if 文件系统 is None:
            return None
        return 文件系统.宿主路径转进程路径(宿主路径)

    def 拆离模态(自身,模态):
        '拆离有类型的适配器拥有模态元数据'
        if 模态 is None:
            return None
        return list(模态)

    def 列出模型(自身,提供方):
        '发现一条已注册提供方通告的模型'
        适配器=自身.获取注册(提供方).适配器
        模型列表=适配器.列出模型(提供方)
        见过的标识=set()
        结果=[]
        for 模型 in 模型列表:
            描述非法='description' in 模型 and not isinstance(模型['description'],str)
            非法=not isinstance(模型.get('provider'),str) or 模型.get('provider')!=提供方 or not isinstance(模型.get('id'),str) or len(模型.get('id') or '')==0 or not isinstance(模型.get('name'),str) or len(模型.get('name') or '')==0 or 描述非法 or 模型.get('id') in 见过的标识
            if 非法:
                raise 语言模型错误('适配器为提供方 "'+提供方+'" 返回了非法或重复的模型元数据','INVALID_CATALOG')
            见过的标识.add(模型['id'])
            输入模态=自身.拆离模态(模型['inputModalities'] if 'inputModalities' in 模型 else None)
            信息={'provider':模型['provider'],'id':模型['id'],'name':模型['name']}
            if 'description' in 模型:
                信息['description']=模型['description']
            if 输入模态 is not None:
                信息['inputModalities']=输入模态
            结果.append(信息)
        return 结果

    def 解析模型信息(自身,提供方,模型):
        '从拥有一条精确路由的适配器解析并校验全部元数据'
        return 自身.按注册解析模型信息(自身.获取注册(提供方),模型)

    def 按注册解析模型信息(自身,注册,模型):
        '按已捕获注册解析模型信息'
        提供方=注册.提供方.标识
        解析结果=注册.适配器.解析模型(提供方,模型)
        return 自身.规范化模型信息(注册,模型,解析结果)

    def 规范化模型信息(自身,注册,模型,解析结果):
        '校验并拆离一次适配器返回的精确模型结果'
        提供方=注册.提供方.标识
        #身份和描述先拦住，上下文窗口必须是正整数
        描述非法='description' in 解析结果 and not isinstance(解析结果['description'],str)
        if not isinstance(解析结果.get('provider'),str) or 解析结果.get('provider')!=提供方 or not isinstance(解析结果.get('id'),str) or 解析结果.get('id')!=模型 or not isinstance(解析结果.get('name'),str) or len(解析结果.get('name') or '')==0 or 描述非法:
            raise 语言模型错误('适配器为提供方 "'+提供方+'" 模型 "'+模型+'" 返回了非法的精确模型元数据','INVALID_MODEL_INFO')
        上下文=解析结果.get('context') if 'context' in 解析结果 else None
        if 上下文 is not None:
            窗口=上下文.get('contextWindow')
            是整数=isinstance(窗口,(int,float)) and not isinstance(窗口,bool) and math.isfinite(窗口) and 窗口==int(窗口)
            if not 是整数 or 窗口<=0:
                raise 语言模型错误('适配器为提供方 "'+提供方+'" 模型 "'+模型+'" 返回了非法的上下文元数据','INVALID_MODEL_CONTEXT')
        输入模态=自身.拆离模态(解析结果['inputModalities'] if 'inputModalities' in 解析结果 else None)
        系统提示词更新=解析结果.get('systemPromptUpdate') if 'systemPromptUpdate' in 解析结果 else None
        if 系统提示词更新 is not None and 系统提示词更新!='in-history':
            raise 语言模型错误('适配器为提供方 "'+提供方+'" 模型 "'+模型+'" 返回了非法的系统提示更新模式','INVALID_MODEL_INFO')
        工具更新=解析结果.get('toolUpdate') if 'toolUpdate' in 解析结果 else None
        if 工具更新 is not None and 工具更新!='in-history' and 工具更新!='addition-only':
            raise 语言模型错误('适配器为提供方 "'+提供方+'" 模型 "'+模型+'" 返回了非法的工具更新模式','INVALID_MODEL_INFO')
        #默认 maxTokens 必须是正安全整数
        默认上限=解析结果.get('defaultMaxTokens') if 'defaultMaxTokens' in 解析结果 else None
        if 默认上限 is not None:
            是安全整数=isinstance(默认上限,(int,float)) and not isinstance(默认上限,bool) and math.isfinite(默认上限) and 默认上限==int(默认上限) and abs(默认上限)<=9007199254740991#正安全整数
            if not 是安全整数 or 默认上限<=0:
                raise 语言模型错误('适配器为提供方 "'+提供方+'" 模型 "'+模型+'" 返回了非法的默认 maxTokens','INVALID_MODEL_MAX_TOKENS')
        上下文对象=None if 上下文 is None else 模型上下文(int(上下文['contextWindow']))
        #推理力度不得空、不得重复，默认力度必须在列表里
        推理=解析结果.get('reasoning') if 'reasoning' in 解析结果 else None
        推理对象=None
        if 推理 is not None:
            if len(推理['efforts'])==0:
                raise 语言模型错误('适配器为提供方 "'+提供方+'" 模型 "'+模型+'" 返回了非法的推理元数据','INVALID_MODEL_REASONING')
            见过的标识=set()
            力度列表=[]
            for 力度 in 推理['efforts']:
                力度描述非法='description' in 力度 and not isinstance(力度['description'],str)
                非法=not isinstance(力度.get('id'),str) or len(力度.get('id') or '')==0 or not isinstance(力度.get('name'),str) or len(力度.get('name') or '')==0 or 力度描述非法 or 力度.get('id') in 见过的标识
                if 非法:
                    raise 语言模型错误('适配器为提供方 "'+提供方+'" 模型 "'+模型+'" 返回了非法或重复的推理力度元数据','INVALID_MODEL_REASONING')
                见过的标识.add(力度['id'])
                力度列表.append(推理力度信息(
                    力度['id'],
                    力度['name'],
                    力度['description'] if 'description' in 力度 else None,
                ))
            if 'defaultEffort' in 推理 and 推理['defaultEffort'] not in 见过的标识:
                raise 语言模型错误('适配器为提供方 "'+提供方+'" 模型 "'+模型+'" 返回了未知的默认推理力度','INVALID_MODEL_REASONING')
            推理对象=模型推理信息(
                tuple(力度列表),
                推理['defaultEffort'] if 'defaultEffort' in 推理 else None,
            )
        return 已解析模型信息(
            提供方,
            模型,
            解析结果['name'],
            解析结果['description'] if 'description' in 解析结果 else None,
            None if 输入模态 is None else tuple(输入模态),
            上下文对象,
            None if 默认上限 is None else int(默认上限),
            推理对象,
            系统提示词更新,
            工具更新,
        )

    def 解析调用配置(自身,配置):
        '对照精确模型能力校验一次对话调用配置，并物化适配器配置的默认值'
        return 自身.按注册解析调用(自身.获取注册(配置['provider']),配置).配置

    def 按注册解析调用(自身,注册,配置):
        '按已捕获注册解析调用'
        信息=自身.按注册解析模型信息(注册,配置['model'])
        return 自身.用信息解析调用(配置,信息)

    def 用信息解析调用(自身,配置,信息):
        '对照已绑定的精确模型结果校验请求控件'
        #请求没写 maxTokens 时，用模型上的默认上限
        if 'maxTokens' not in 配置 and 信息.默认最大令牌 is not None:
            带默认配置=dict(配置)
            带默认配置['maxTokens']=信息.默认最大令牌
        else:
            带默认配置=配置
        推理=信息.推理
        请求力度=带默认配置.get('reasoningEffort') if 'reasoningEffort' in 带默认配置 else None
        生效配置=带默认配置
        #不支持推理却带了力度就拒绝；支持则把默认力度写进配置
        if 推理 is None:
            if 请求力度 is not None:
                raise 语言模型错误('提供方 "'+配置['provider']+'" 模型 "'+配置['model']+'" 不支持推理力度 "'+str(请求力度)+'"','UNSUPPORTED_REASONING_EFFORT')
        else:
            生效=请求力度 if 请求力度 is not None else 推理.默认力度
            if 生效 is not None:
                命中=False
                for 力度 in 推理.力度列表:
                    if 力度.标识==生效:
                        命中=True
                        break
                if not 命中:
                    raise 语言模型错误('提供方 "'+配置['provider']+'" 模型 "'+配置['model']+'" 不支持推理力度 "'+str(生效)+'"','UNSUPPORTED_REASONING_EFFORT')
                if 请求力度!=生效:
                    生效配置=dict(带默认配置)
                    生效配置['reasoningEffort']=生效
        return 解析调用结果(生效配置,信息,信息.上下文)

    def 准备调用(自身,配置,配置回调=None):
        '在其当前适配器注册下解析一次调用，返回一次性句柄'
        提供方=配置['provider']
        模型=配置['model']
        控件=dict(配置)
        控件.pop('provider',None)
        控件.pop('model',None)
        注册=自身.获取注册(提供方)
        适配器调用=注册.适配器.准备调用(提供方,模型)
        模型信息=自身.规范化模型信息(注册,模型,适配器调用.模型)
        #回调只改控件，路由和模型随后写回
        if 配置回调 is None:
            提议=配置
        else:
            选出=配置回调(结构化克隆(控件),结构化克隆(模型信息))
            提议=dict(选出)
            提议['provider']=提供方
            提议['model']=模型
        解析结果=自身.用信息解析调用(提议,模型信息)
        解析后的配置=结构化克隆(解析结果.配置)
        #句柄上的 context 仍是跨包驼峰字典
        if 解析结果.上下文 is None:
            上下文=None
        else:
            上下文={'contextWindow':解析结果.上下文.上下文窗口}
        #请求里没有、解析后才有的力度和上限，记成适配器默认
        适配器默认={}
        if 'reasoningEffort' not in 提议 and 'reasoningEffort' in 解析后的配置:
            适配器默认['reasoningEffort']=True
        if 'maxTokens' not in 提议 and 'maxTokens' in 解析后的配置:
            适配器默认['maxTokens']=True
        已分派=False
        def 分派(选项):
            '一次性分派'
            nonlocal 已分派
            if 已分派:
                raise 语言模型错误('一次已准备的语言模型调用只能分派一次','INVALID_PREPARED_CALL')
            if not 调用配置相等(选项,解析后的配置):
                raise 语言模型错误('已准备的语言模型调用在适配器分派前配置被改了','INVALID_PREPARED_CALL')
            已分派=True
            return 自身.带注册流出(选项,已准备流出(
                注册,解析后的配置,模型信息,适配器调用.流,
            ))
        句柄={'config':解析后的配置,'retryPolicy':注册.重试政策,'adapterDefaults':适配器默认,'stream':分派}
        if 上下文 is not None:
            句柄['context']=上下文
        if 模型信息.输入模态 is not None:
            句柄['inputModalities']=模型信息.输入模态
        if 模型信息.系统提示词更新 is not None:
            句柄['systemPromptUpdate']=模型信息.系统提示词更新
        if 模型信息.工具更新 is not None:
            句柄['toolUpdate']=模型信息.工具更新
        return 句柄

    def 获取注册(自身,提供方):
        '按路由获取注册'
        if 提供方 not in 自身.适配器表:
            raise 无适配器('提供方 "'+提供方+'" 没有已注册的适配器')
        注册=自身.适配器表[提供方]
        return 注册

    def 按适配器过滤(自身,选项,适配器):
        '去掉其历史路由由另一适配器拥有的回放状态'
        消息列表=[]
        原消息=选项['messages']
        for 消息 in 原消息:
            if 消息.get('role')!='assistant' or 'source' not in 消息:
                消息列表.append(消息)
                continue
            来源=消息['source']
            if 来源.get('kind')!='model' or 'replayState' not in 来源:
                消息列表.append(消息)
            elif 来源.get('provider') in 自身.适配器表 and 自身.适配器表[来源.get('provider')].适配器 is 适配器:#同一适配器实例则保留
                消息列表.append(消息)
            else:
                新来源={'kind':'model','provider':来源['provider'],'model':来源['model']}#不含 replayState
                新消息=dict(消息)
                新消息['source']=新来源
                消息列表.append(冻结消息(新消息))
        下标=0
        全同=True
        while 下标<len(消息列表):
            if 消息列表[下标] is not 原消息[下标]:
                全同=False
                break
            下标+=1
        if 全同:
            return 选项
        过滤后=dict(选项)
        过滤后['messages']=消息列表
        return 过滤后

    def 适配器流(自身,选项,准备好的调用=None):
        '最终适配器边界。选择、分派与迭代失败都变成终止失败块'
        #没准备过就现查注册并解析；准备过的必须仍是当时的配置
        if 请求来源键 in 选项:
            选项=dict(选项)
            del 选项[请求来源键]
        try:
            if 准备好的调用 is None:
                注册=自身.获取注册(选项['provider'])
            else:
                注册=准备好的调用.注册
            适配器=注册.适配器
            if 准备好的调用 is None:
                适配器调用=适配器.准备调用(选项['provider'],选项['model'])
                模型信息=自身.规范化模型信息(注册,选项['model'],适配器调用.模型)
                解析后的配置=自身.用信息解析调用(选项,模型信息).配置
                分派入口=适配器调用.流
            else:
                模型信息=准备好的调用.模型信息
                解析后的配置=准备好的调用.配置
                分派入口=准备好的调用.分派
            if 准备好的调用 is not None and not 调用配置相等(选项,解析后的配置):
                raise 语言模型错误('已准备的语言模型调用在适配器分派前配置被改了','INVALID_PREPARED_CALL')
            if 调用配置相等(选项,解析后的配置):
                解析后的选项=选项
            else:
                解析后的选项=dict(选项)
                解析后的选项.update(解析后的配置)
            #文件永不原生分派：每条路由都收到句柄文本；仅文本路由再投影图片
            投影消息=解析后的选项['messages']
            if any(内容含文件(消息.get('content') or []) for 消息 in 投影消息):
                投影消息=投影文件为文本(投影消息,lambda 引用:自身._文件读取路径(引用))
            模态=模型信息.输入模态
            if (模态 is not None and 'image' not in 模态
                and any(内容含图片(消息.get('content') or []) for 消息 in 投影消息)):
                投影消息=投影图片为仅文本(投影消息)
            工具投影=投影工具更新(投影消息,解析后的选项.get('tools'),模型信息.工具更新,解析后的选项.get('toolHistory'))
            投影消息=工具投影.消息
            投影工具=工具投影.工具
            消息变了=投影消息 is not 解析后的选项['messages']
            工具变了=投影工具 is not 解析后的选项.get('tools')
            if not 消息变了 and not 工具变了:
                分派选项=解析后的选项
            else:
                分派选项=dict(解析后的选项)
                分派选项['messages']=投影消息
                if 投影工具 is not None:
                    分派选项['tools']=投影工具
            流=分派入口(自身.按适配器过滤(分派选项,适配器))
            迭代器=iter(流)
        except Exception as 错误:#适配器契约未收窄抛出类型，一律收成终止失败块
            yield 适配器失败块(错误)
            return
        while True:
            try:
                值=next(迭代器)
                项=迭代步(False,值)
            except StopIteration:
                项=迭代步(True)
            except Exception as 错误:#适配器契约未收窄抛出类型，一律收成终止失败块
                yield 适配器失败块(错误)
                return
            if 项.结束:
                return
            yield 项.本步产出

    def 流式(自身,选项):
        '把一次模型调用流成原始块'
        return 自身.带注册流出(选项)

    def 带注册流出(自身,选项,准备好的调用=None):
        '经可选捕获注册流出'
        def 内层(*位置参数):
            '最终适配器边界；忽略瀑布多余参数'
            return 自身.适配器流(选项,准备好的调用)
        return 自身.ctx.链式拦截(自身,'llm/stream',选项,内层)

#中文消费方别名
大模型运行时=语言模型运行时
默认=语言模型运行时#默认导出运行时
