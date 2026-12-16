'最小原生思考元数据；耐久 Harness 块拥有全部响应文本'
from ...llm import 语言模型错误 as 大模型错误,回放状态非法

__all__=['对象','回放状态','读取回放']

def 对象(原始值,回放=False):
    '在提供方与耐久读取处拒绝畸形 JSON 对象。回放信封对不上时用回放状态非法'
    if not isinstance(原始值,dict):
        if 回放:
            raise 回放状态非法('DeepSeek 消息期望一个 JSON 对象')
        raise 大模型错误('DeepSeek 消息期望一个 JSON 对象','MALFORMED_RESPONSE')
    return 原始值

def 回放状态(模型,块列表):
    '构造响应元数据，不复制助手文本'
    return {'response':{'kind':'deepseek-messages','version':1,'model':模型},'blocks':块列表}

def 读取回放(消息,模型,降级=None):
    '校验原生回放，序列化耐久内容前丢掉不可用元数据'
    try:
        return 校验回放(消息,模型)
    except 回放状态非法 as 错误:
        if 降级 is not None:
            降级(str(错误))
        return None

def 校验回放(消息,模型):
    '校验耐久回放信封'
    来源=消息['source']
    #不是模型来源，或没有回放信封，就当这段没有回放
    if 来源.get('kind')!='model' or 'replayState' not in 来源 or 来源['replayState'] is None:
        return None
    def 失败(细节):
        '不可用回放'
        raise 回放状态非法('DeepSeek 消息回放：'+细节)
    #种类、版本、模型和块数都要和耐久消息对齐
    信封=对象(来源['replayState'],回放=True)
    响应=对象(信封.get('response'),回放=True)
    if 响应.get('kind')!='deepseek-messages' or 响应.get('version')!=1:
        失败('不支持的种类或版本')
    if 响应.get('model')!=来源.get('model'):
        失败('模型与助手来源模型不一致')
    块列表=信封.get('blocks')
    if (not isinstance(块列表,list)) or len(块列表)!=len(消息['content']):
        失败('块数量不一致')
    #逐块核对类型；签名只允许出现在 reasoning 上
    结果=[]
    下标=0
    for 原始块 in 块列表:
        回放块=对象(原始块,回放=True)
        内容块=消息['content'][下标] if 下标<len(消息['content']) else None
        类型=回放块.get('type')
        if 内容块 is None or 类型!=内容块.get('type') or 类型 not in ('text','reasoning','tool-call'):
            失败('块类型不一致')
        if 'signature' in 回放块 and 回放块['signature'] is not None and (类型!='reasoning' or not isinstance(回放块['signature'],str)):
            失败('签名非法')
        条目={'type':类型}
        if isinstance(回放块.get('signature'),str):
            条目['signature']=回放块['signature']
        结果.append(条目)
        下标+=1
    #回放里的模型与这次请求不同，则整段不用
    if 响应.get('model')!=模型:
        return None
    return 结果
