'LSP 基础协议的 Content-Length 帧。头段以 CRLF CRLF 结束，只认 Content-Length，其它头忽略'
import json

头段结束=b'\r\n\r\n'#基础协议的头体分隔

class 帧协议错误(Exception):
    '头超限、Content-Length 非法，或正文超过调用方上限'

def 编码内容长度帧(正文):
    '正文是 UTF-8 字节。头里的长度是字节数，不是字符数'
    头=b'Content-Length: '+str(len(正文)).encode('ascii')+头段结束
    return 头+正文

class 内容长度帧解码器:
    '缓冲入站字节，每次推入返回已经到齐的正文，尚未到齐的留在缓冲'
    def __init__(自身,最大消息字节,头段上限字节):
        '两个上限都由调用方传入，本模块不另写死'
        自身._最大消息字节=最大消息字节
        自身._头段上限字节=头段上限字节
        自身._缓冲=b''

    def 推入(自身,输入块):
        '追加一块字节，返回本轮切出的正文列表。头或长度非法时抛帧协议错误'
        自身._缓冲+=输入块
        正文列表=[]
        #一块输入里可能有多帧，切完才返回
        while True:
            分隔位置=自身._缓冲.find(头段结束)
            if 分隔位置<0:
                if len(自身._缓冲)>自身._头段上限字节:#分隔一直不来
                    raise 帧协议错误('LSP header exceeded '+str(自身._头段上限字节)+' bytes without a terminator')#措辞对齐上游
                return 正文列表
            if 分隔位置>自身._头段上限字节:
                raise 帧协议错误('LSP header exceeded '+str(自身._头段上限字节)+' bytes')
            try:#头必须是 ASCII
                头文本=自身._缓冲[:分隔位置].decode('ascii')
            except UnicodeDecodeError as 解码错误:
                raise 帧协议错误('LSP 头不是 ASCII：'+str(解码错误))
            正文长度=None
            for 行 in 头文本.split('\r\n'):
                冒号=行.find(':')
                if 冒号<0:
                    continue
                if 行[:冒号].strip().lower()!='content-length':#其它头忽略，含 Content-Type
                    continue
                值文本=行[冒号+1:].strip()
                十进制=值文本!=''
                if 十进制:
                    for 字符 in 值文本:#只收 ASCII 数字，符号、小数、指数都拒绝
                        if 字符<'0' or 字符>'9':
                            十进制=False
                            break
                if not 十进制:
                    raise 帧协议错误('invalid Content-Length header: '+json.dumps(行,ensure_ascii=False))
                正文长度=int(值文本)#第一个 Content-Length 生效
                break
            if 正文长度 is None:
                raise 帧协议错误('LSP 头块缺少 Content-Length：'+json.dumps(头文本,ensure_ascii=False))
            if 正文长度>自身._最大消息字节:#超限就不再等正文
                raise 帧协议错误('LSP message length '+str(正文长度)+' exceeds the '+str(自身._最大消息字节)+'-byte limit')
            正文起点=分隔位置+len(头段结束)
            正文终点=正文起点+正文长度#长度 0 时与起点相同
            #正文未到齐时不消费头，留给下一块
            if len(自身._缓冲)<正文终点:
                return 正文列表
            正文列表.append(自身._缓冲[正文起点:正文终点])
            自身._缓冲=自身._缓冲[正文终点:]
