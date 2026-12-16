'准备插件贡献的请求字段，并在 HTTP 接受后提交投递'
import json
from dataclasses import dataclass as 数据类
from ....基础设施.通用工具 import 紧凑json编码
from ...llm import 语言模型错误 as 大模型错误,错误链

__all__=['准备请求扩展','请求扩展结果','扩展准备结果']

@数据类(frozen=True)
class 扩展准备结果:
    '本请求要合并的字段，以及 HTTP 成功后要跑的接纳'
    字段表:dict
    接纳:object

@数据类(frozen=True)
class 请求扩展结果:
    '合并后的请求字节，以及 HTTP 成功后要跑的接纳'
    载荷:str
    接纳:object

def 准备请求扩展(请求体,选项,准备,被省略=None,未接纳=None):
    '合并贡献且不替换 Messages 字段。准备失败报 REQUEST_EXTENSION；序列化失败则只发基础请求'
    try:
        请求=dict(选项)
        请求['body']=请求体
        扩展=准备(请求)
    except Exception as 错误:
        raise 大模型错误('DeepSeek 请求扩展准备失败：'+错误链(错误),'REQUEST_EXTENSION',{'cause':错误})
    字段列表=list(扩展.字段表.keys())
    for 字段 in 字段列表:
        if 字段 in 请求体:
            raise 大模型错误('DeepSeek 请求扩展字段 '+json.dumps(字段,ensure_ascii=False)+' 与基础请求冲突','REQUEST_EXTENSION')
    try:
        合并=dict(请求体)
        合并.update(扩展.字段表)
        载荷=紧凑json编码(合并)
    except Exception as 错误:
        基础=紧凑json编码(请求体)
        if 被省略 is not None:
            被省略(字段列表,错误)
        def 空接纳():
            '序列化失败则不提交，贡献方下次再发'
            return None
        return 请求扩展结果(基础,空接纳)
    def 接纳():
        'HTTP 成功后提交贡献；接纳失败只报告，不让请求失败'
        try:
            扩展.接纳()
        except Exception as 错误:
            if 未接纳 is not None:
                未接纳(错误)
    return 请求扩展结果(载荷,接纳)
