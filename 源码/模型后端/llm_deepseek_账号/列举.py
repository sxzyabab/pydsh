'DeepSeek GET /models：一次带鉴权的请求，并逐条解码。字段表是列出 JSON 里的对象，本构建模态是会发送的 text 与 image'
import json,threading#正文与读完等待
import urllib.request
from urllib.error import HTTPError,URLError#状态与重定向
from urllib.request import Request
from dataclasses import dataclass as 数据类
from ...工具.超时 import 取超时
from ...基础设施.通用工具 import 是否正安全整数
from ..llm import 应用身份,归属头,大模型错误

__all__=(
    '列举超时码','解析模型列举','请求模型列举',
    '客户端要求','能力事实','模型能力','列举条目','模型列举',
)#仅中文公开名

本构建模态=('text','image')
列举超时码='MODEL_LISTING_TIMEOUT'

class 拒绝重定向(urllib.request.HTTPRedirectHandler):
    '重定向即失败，凭据留在请求的源站'
    def redirect_request(自身,请求,文件对象,状态码,消息,响应头,新网址):
        '任何重定向都拒绝'
        raise URLError('已拒绝重定向')#不把目标地址写进消息

拒绝重定向打开器=urllib.request.build_opener(拒绝重定向())#替换默认跟随

@数据类(frozen=True)
class 客户端要求:
    'client_requirements 解出的本产品要求'
    种类:str
    版本:str=None

@数据类(frozen=True)
class 能力事实:
    '一条可用模型从列出里收下的能力'
    输入模态:list
    上下文窗口:int=None
    最大输出令牌:int=None
    系统提示更新:str=None

@数据类(frozen=True)
class 模型能力:
    '列出的模型能否被 Messages 驱动'
    可用:bool
    原因:str=None
    事实:能力事实=None

@数据类(frozen=True)
class 列举条目:
    '一条有可用 id 的列出模型'
    标识:str
    要求:客户端要求
    能力:模型能力
    名称:str=None

@数据类(frozen=True)
class 模型列举:
    '一次 /models 解码：可用条目与跳过行数'
    条目:list
    跳过数:int

def 读作字段表(字段值):
    '只接受 dict'
    if type(字段值) is dict:
        return 字段值
    return None

def 筛选已知模态(模态声明):
    '按列出顺序去重；声明不是数组时为空'
    if type(模态声明) is not list:
        return None
    顺序={}
    下标=0
    for 模态项 in 模态声明:
        if 模态项 not in 顺序:
            顺序[模态项]=下标
        下标+=1
    命中=[]
    for 模态 in 本构建模态:
        if 模态 in 顺序:
            命中.append(模态)
    def 读取模态位置(模态):
        '按列出中的首次下标'
        return 顺序[模态]
    命中.sort(key=读取模态位置)
    return 命中

def 读取容量(容量声明):
    '缺席由调用方区分；null 与非正安全整数均为非法'
    if 是否正安全整数(容量声明):
        return 容量声明
    return False

def 解析客户端要求(条目):
    'client_requirements 缺席或没有本产品时为 none'
    if 'client_requirements' not in 条目:
        return 客户端要求('none')
    要求表=读作字段表(条目['client_requirements'])
    if 要求表 is None:
        return 客户端要求('invalid')
    产品=应用身份['product']
    if 产品 not in 要求表:
        return 客户端要求('none')
    自家=读作字段表(要求表[产品])
    if 自家 is None:
        return 客户端要求('invalid')
    if 'min_version' not in 自家:
        return 客户端要求('none')
    版本=自家['min_version']
    if type(版本) is str and len(版本)>0:
        return 客户端要求('min-version',版本)
    return 客户端要求('invalid')

def 解析模型能力(条目):
    '没有 anthropic_messages、文本输出或受支持输入时不可用'
    接口能力=读作字段表(条目['api_capabilities']) if 'api_capabilities' in 条目 else None
    消息=读作字段表(接口能力['anthropic_messages']) if 接口能力 is not None and 'anthropic_messages' in 接口能力 else None
    if 消息 is None:
        return 模型能力(False,'未声明 api_capabilities.anthropic_messages')
    if 'output_modalities' not in 条目:#缺席默认文本
        输出=['text']
    else:
        输出=筛选已知模态(条目['output_modalities'])
    if 输出 is None or 'text' not in 输出:
        return 模型能力(False,'未声明文本输出')
    if 'input_modalities' not in 条目:#缺席默认文本
        输入=['text']
    else:
        输入=筛选已知模态(条目['input_modalities'])
    if 输入 is None or len(输入)==0:
        return 模型能力(False,'未声明 DeepSeek Harness 支持的输入模态')
    窗口=读取容量(条目['context_window']) if 'context_window' in 条目 else None
    最大输出=读取容量(条目['max_output_tokens']) if 'max_output_tokens' in 条目 else None
    if 窗口 is False or 最大输出 is False:
        return 模型能力(False,'声明了非法的 context_window 或 max_output_tokens')
    系统提示更新=None#没声明就不带
    if 'system_prompt_update' in 消息:
        更新=消息['system_prompt_update']
        系统提示更新='in-history' if 更新=='in-history' else 'leading-only'#其它都读成 leading-only
    事实=能力事实(输入,窗口,最大输出,系统提示更新)
    return 模型能力(True,事实=事实)

def 解析模型列举(正文):
    """逐条解码一个 /models 正文。
    正文是已解析的 JSON。
    返回有可用 id 的条目，顺序与列出一致。
    没有 data 数组或没有可用条目时抛大模型错误 INVALID_RESPONSE
    """
    正文根=读作字段表(正文)
    数据=正文根['data'] if 正文根 is not None and 'data' in 正文根 else None
    if type(数据) is not list:
        raise 大模型错误('DeepSeek 模型列表没有 "data" 数组','INVALID_RESPONSE')
    条目=[]
    见过的标识=set()
    for 列举行 in 数据:
        记录=读作字段表(列举行)
        标识=记录['id'] if 记录 is not None and 'id' in 记录 else None
        if 记录 is None or type(标识) is not str or len(标识)==0 or 标识 in 见过的标识:
            continue
        见过的标识.add(标识)
        名称=None
        if type(记录.get('name')) is str and len(记录['name'])>0:
            名称=记录['name']
        条目.append(列举条目(标识,解析客户端要求(记录),解析模型能力(记录),名称))
    if len(条目)==0:
        raise 大模型错误('DeepSeek 模型列表不含任何模型条目','INVALID_RESPONSE')
    return 模型列举(条目,len(数据)-len(条目))#跳过数含无 id 与重复 id

def 读取列举正文(请求对象,限制):
    '工作线程读完正文。截止到点则不再等。返回状态与文本'
    结果盒={}
    完成=threading.Event()
    def 读取正文():
        '打开并读完正文，HTTP 错误状态也先读正文'
        响应=None
        try:
            响应=拒绝重定向打开器.open(请求对象)
            结果盒['状态']=响应.status
            结果盒['文本']=响应.read().decode('utf-8','replace')
        except HTTPError as 错误:#非 2xx 仍是一份响应
            try:#先读正文，读失败才算传输失败
                结果盒['状态']=错误.code
                结果盒['文本']=错误.read().decode('utf-8','replace')
            except Exception as 读错误:
                结果盒['错误']=读错误
            finally:
                try:
                    错误.close()
                except Exception:#关闭失败不能替代已记下的正文或读错误
                    pass
        except Exception as 错误:#网络或重定向
            结果盒['错误']=错误
        finally:
            if 响应 is not None:
                try:
                    响应.close()
                except Exception:#关闭失败不能替代已经记下的正文
                    pass
            完成.set()
    threading.Thread(target=读取正文,daemon=True).start()
    while not 完成.wait(0.05):
        到期=取超时(限制,列举超时码)
        if 到期 is not None:
            raise 到期
    if '错误' in 结果盒:
        raise 结果盒['错误']
    return 结果盒['状态'],结果盒['文本']

def 请求模型列举(网址,鉴权头,限制):
    """请求并解码一次模型列出。重定向失败，凭据留在请求的源站。
    网址是列出端点。
    鉴权头是该端点要带上的头。
    限制是这次交换的截止。
    返回解码后的列出。
    截止先到为 TIMEOUT，网络失败为 TRANSPORT，非 2xx 为 HTTP_<status>，非 JSON 为 INVALID_RESPONSE
    """
    请求头=dict(归属头())
    请求头['accept']='application/json'
    请求头.update(鉴权头)#调用方头可覆盖
    请求对象=Request(网址,headers=请求头,method='GET')
    try:
        状态,文本=读取列举正文(请求对象,限制)
    except Exception as 错误:
        到期=取超时(错误,列举超时码)#异常本身是本截止
        if 到期 is None:#否则看截止对象是否已到点
            到期=取超时(限制,列举超时码)
        if 到期 is not None:
            raise 大模型错误('DeepSeek 模型列表请求 '+网址+' 在 '+str(到期.timeoutMs)+' 毫秒后超时','TIMEOUT',{'cause':错误})
        raise 大模型错误('无法到达 '+网址,'TRANSPORT',{'cause':错误})
    if 状态<200 or 状态>=300:
        raise 大模型错误(网址+' answered HTTP '+str(状态),'HTTP_'+str(状态),{'status':状态})
    try:
        正文=json.loads(文本)
    except json.JSONDecodeError as 错误:
        raise 大模型错误(网址+' 的回复不是 JSON','INVALID_RESPONSE',{'cause':错误})
    return 解析模型列举(正文)
