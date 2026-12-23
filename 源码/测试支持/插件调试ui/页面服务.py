'''调试端点是挂在主 web 同一端口上的 WSGI 中间件。页面用标准库拼字符串，树坏了也不依赖桥。'''
from __future__ import annotations
import json,os,traceback
from collections.abc import Callable as 可调用
from datetime import datetime
from html import escape as 转义
from ...基础设施.通用工具 import 重载运算符
from .现场 import 调试快照,调试现场

__all__=[
    '调试中间件','造页面','状态对象','状态句','读取进程信息','写应答',
    '路径前缀','路径首页','路径状态','路径数据',
]

路径前缀='/__debug__'#特殊路由从根开始，双下划线命名；正常业务永不使用这个名称
路径首页='/__debug__/cordis/pluginstatus'
路径状态='/__debug__/cordis/pluginstatus.txt'
路径数据='/__debug__/cordis/pluginstatus.json'

页面样式='''
:root{color-scheme:light}
body{font-family:ui-sans-serif,system-ui,"Segoe UI",sans-serif;margin:0;padding:24px;background:#f6f7f9;color:#111827}
.页{max-width:1200px;margin:0 auto}
h1{font-size:20px;margin:0 0 4px}
h2{font-size:15px;margin:0 0 8px}
.提示{color:#6b7280;font-size:13px;margin:0 0 20px;line-height:1.6}
.区{background:#fff;border-radius:10px;box-shadow:0 1px 4px rgb(0 0 0 / 8%);padding:16px;margin-bottom:20px}
.错{color:#b91c1c}
.表{border-collapse:collapse;font-size:13px}
.表 th{text-align:left;font-weight:500;color:#6b7280;padding:2px 16px 2px 0;white-space:nowrap}
.表 td{padding:2px 0;font-variant-numeric:tabular-nums;word-break:break-all}
.日{background:#0f172a;color:#e2e8f0;padding:10px;border-radius:8px;font-size:11px;line-height:1.5;overflow:auto;max-height:420px;white-space:pre-wrap;word-break:break-word;margin:0}
details{margin-bottom:10px}
summary{cursor:pointer;font-size:13px;font-weight:600;padding:4px 0;color:#1f2937}
.空{color:#9ca3af;font-size:13px}
'''

def 读取进程信息()->dict:
    '这一页所属进程的姿态。热重启时父进程与子进程各看各的'
    角色='子（应用进程）' if os.environ.get('WERKZEUG_RUN_MAIN')=='true' else '父（监视进程）'
    return {
        '进程号':os.getpid(),
        '角色':角色,
        '读取时刻':datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    }

def 状态对象(快照:调试快照)->dict:
    '给脚本读的全部事实。键一律中文，与页面上一一对应'
    事实={'进程':读取进程信息()}
    事实.update(快照.组字典())
    return 事实

def 状态句(快照:调试快照)->str:
    '纯文本自检。不碰树、不碰桥，主页面画不出来时用它确认服务端这一侧是活的'
    事实=状态对象(快照)
    行=['插件调试界面在运行','']
    for 名,值 in 事实['进程'].items():
        行.append(名+': '+str(值))
    行.append('')
    行.append('失败原因: '+(事实['失败原因'] if 事实['失败原因'] is not None else '（无）'))
    行.append('备注: '+(事实['备注'] if 事实['备注'] is not None else '（无）'))
    行.append('日志频道: '+str(len(事实['日志']))+' 个')
    return '\n'.join(行)+'\n'

def _文本(值:object)->str:
    '一律转成文本'
    return '' if 值 is None else str(值)

def _段落(标题:str,正文:object,类名:str='')->str:
    '一块：标题加等宽正文。正文为空时整块不要'
    if 正文 is None:
        return ''
    return ('<div class="区"><h2 class="'+类名+'">'+转义(标题)+'</h2>'
        +'<pre class="日">'+转义(_文本(正文))+'</pre></div>')

def _进程区(事实:dict)->str:
    '这一页所属进程的姿态'
    行=''.join('<tr><th>'+转义(名)+'</th><td>'+转义(_文本(值))+'</td></tr>'
        for 名,值 in 事实['进程'].items())
    return '<div class="区"><h2>进程</h2><table class="表">'+行+'</table></div>'

def _日志区(事实:dict)->str:
    '各频道日志。框架频道排在最前，其余按首次写入顺序'
    日志=事实['日志']
    if len(日志)==0:
        体='<p class="空">还没有日志：树可能还没开始建，或建树失败时不再读它。</p>'
    else:
        块=[]
        for 频道 in 日志:
            行数=len(频道['文本'].splitlines())
            块.append('<details><summary>'+转义(_文本(频道['频道']))
                +'（'+str(行数)+' 行）</summary><pre class="日">'
                +转义(_文本(频道['文本']))+'</pre></details>')
        体=''.join(块)
    return ('<div class="区"><h2>日志</h2>'
        '<p class="提示">框架频道 cordis 排在最前，其余按首次写入顺序。'
        '每个频道只保留最近若干条。建树失败时不读日志：那时候树还不可信。</p>'
        +体+'</div>')

def 造页面(事实:dict)->str:
    '整页。纯字符串，只用标准库，不碰桥也不碰树'
    段=[_进程区(事实)]
    失败=_段落('建树失败',事实['失败原因'],'错')
    if 失败:
        段.append(失败)
    备注=_段落('说明',事实['备注'])
    if 备注:
        段.append(备注)
    段.append(_日志区(事实))
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
        '<title>插件调试界面</title><style>'+页面样式+'</style></head><body>'
        '<main class="页"><h1>插件加载现场</h1>'
        '<p class="提示">只读 cordis 自己记下的加载、停止与错误，加上这个进程的姿态。'
        '每刷新一次就是重新采集。同址还有 <code>pluginstatus.txt</code> 与 '
        '<code>pluginstatus.json</code>。</p>'
        +''.join(段)+'</main></body></html>')

def 写应答(start_response:可调用,正文:str,内容类型:str,状态:str='200 OK')->list:
    '写一条完整的 WSGI 应答。头与正文都按字节给'
    体=正文.encode('utf-8')
    start_response(状态,[('Content-Type',内容类型),
        ('Content-Length',str(len(体))),('Cache-Control','no-store')])
    return [体]

class 调试中间件:
    '包在桥外。树塌了只要 HTTP 还在就能回答'
    def __init__(自身,内层:可调用,现场:调试现场):
        '记下内层应用与现场'
        自身.内层=内层
        自身.现场=现场

    @重载运算符('()')
    def 处理请求(自身,environ:dict,start_response:可调用)->list:
        '路径前缀命中就自己应答，否则交给内层。这一页自己崩了也必须回答，不能挂着连接'
        路径=environ.get('PATH_INFO','')
        if 路径!=路径首页 and not 路径.startswith(路径前缀+'/'):
            return 自身.内层(environ,start_response)
        if environ.get('REQUEST_METHOD','GET') not in ('GET','HEAD'):
            return 写应答(start_response,'只支持 GET','text/plain; charset=utf-8','405 Method Not Allowed')
        try:
            快照=自身.现场.读快照()
        except Exception:#采集坏了说明现场对象已不是预期形态，也要出一页
            快照=调试快照('采集现场时异常：\n\n'+traceback.format_exc(),None,[])
        try:
            if 路径==路径数据:
                正文=json.dumps(状态对象(快照),ensure_ascii=False,indent=2)
                内容类型='application/json; charset=utf-8'
            elif 路径==路径状态:
                正文=状态句(快照)
                内容类型='text/plain; charset=utf-8'
            else:
                正文=造页面(状态对象(快照))
                内容类型='text/html; charset=utf-8'
        except Exception:
            #建页失败也不能抛给 WSGI，否则连接一直不完成
            正文='插件调试页渲染失败：\n\n'+traceback.format_exc()
            内容类型='text/plain; charset=utf-8'
        return 写应答(start_response,正文,内容类型)
