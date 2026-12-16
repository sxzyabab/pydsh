'''回复智能体的候选名单：预设名册与模型名录
名单读得到就交给下拉，读不到就交 None，让对话框退回文字框；这是上游写明的行为
'''
__all__=['读选择','读工作区']


def 读选择(上下文):
    '预设名册与服务商模型名录。某个服务不在就那一边给 None'
    预设=上下文.获取服务('agentPresets',False)
    语言模型=上下文.获取服务('llm',False)
    return {
        '预设':None if 预设 is None else 读预设(预设),
        '提供方':None if 语言模型 is None else 读提供方(语言模型),
    }


def 读预设(预设):
    '可以用的预设，坏掉的不列。每项是 标识 与 名字'
    行列=[]
    for 行 in 预设.远程列出()['presets']:
        if 行.get('broken') is not None:
            continue
        行列.append((行['id'],行.get('name') or 行['id']))
    return 行列


def 读提供方(语言模型):
    '服务商与它下面的模型。每项是 标识、名字、模型列'
    提供方列=[]
    for 提供方 in 语言模型.列出提供方():
        模型列=[]
        for 模型 in 语言模型.列出模型(提供方['id']):
            模型列.append((模型['id'],模型['name']))
        提供方列.append((提供方['id'],提供方['name'],模型列))
    return 提供方列


def 读工作区(上下文):
    '已知工作区，给工作目录挑选用。每项是 路径 与 标题'
    注册表=上下文.获取服务('workspaceRegistry',False)
    if 注册表 is None:
        return ()
    return tuple({'路径':工作区.路径,'标题':工作区.标题} for 工作区 in 注册表.列出())
