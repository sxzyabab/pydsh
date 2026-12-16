'把在线 LLM 注册表投影为浏览器模型名录'
__all__=['构建模型名录']

def 构建模型名录(上下文,默认选择=None):
    '无需会话即可构建模型名录。提供方与模型为 dict'
    if 默认选择 is None:
        默认选择=上下文.agentDefaultModel.当前选择()
    提供方列表=上下文.llm.列出提供方()
    目录项=[]
    #每个提供方列出模型；这一家失败只记一条，其余继续
    for 提供方 in 提供方列表:
        try:
            模型列表=上下文.llm.列出模型(提供方['id'])
            条目表=[]
            for 模型 in 模型列表:
                解析=上下文.llm.解析模型信息(提供方['id'],模型['id'])
                推理=None
                if 解析.推理 is not None:
                    推理块=解析.推理
                    努力列表=[]
                    for 努力项 in 推理块.力度列表:
                        努力={'id':努力项.标识,'name':努力项.名称}
                        if 努力项.描述 is not None:
                            努力['description']=努力项.描述
                        努力列表.append(努力)
                    推理={'efforts':努力列表}
                    if 推理块.默认力度 is not None:
                        推理['defaultEffort']=推理块.默认力度
                条目={'id':模型['id'],'name':模型['name']}
                if 'description' in 模型 and 模型['description'] is not None:
                    条目['description']=模型['description']
                if 推理 is not None:
                    条目['reasoning']=推理
                条目表.append(条目)
            目录项.append({'kind':'group','group':{'id':提供方['id'],'name':提供方['name'],'models':条目表}})
        except (OSError,ValueError,TypeError,KeyError,AttributeError) as 错误:
            目录项.append({'kind':'failure','failure':{'id':提供方['id'],'name':提供方['name'],'message':str(错误)}})

    #默认选择收成 dict，再拆出非空组和失败项
    if isinstance(默认选择,dict):
        默认=dict(默认选择)
    else:
        默认={'provider':默认选择.provider,'model':默认选择.model}
        力度=getattr(默认选择,'reasoningEffort',None)
        if 力度 is not None:
            默认['reasoningEffort']=力度
    组列表=[]
    失败列表=[]
    for 目录条目 in 目录项:
        if 目录条目['kind']=='group' and len(目录条目['group']['models'])>0:
            组列表.append(目录条目['group'])
        if 目录条目['kind']=='failure':
            失败列表.append(目录条目['failure'])
    return {
        'default':默认,
        'routableProviders':[提供方['id'] for 提供方 in 提供方列表],
        'groups':组列表,
        'failures':失败列表,
    }
