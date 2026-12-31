'远程匿名登录页：界面由 pywebbridge 在服务端画，配对流程是 Python 状态机'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import re
lazy from urllib.parse import parse_qs,quote,urlsplit
lazy from pywebbridge.元素 import a,button,code,div,h1,h2,input,label,main,p,section,text
lazy from pywebbridge.桥接服务 import 获取请求信息
lazy from pywebbridge.js import js容器
lazy from .宿主路由 import 是二维码登录
lazy from .配对会话 import 配对会话
if 仅类型检查:
    from .. import 远程连接

__all__=['画不可用页','渲染登录页']

令牌模式=re.compile(r'[A-Za-z0-9_-]{43}')

################################  页面样式  ################################

页样式='''
:root{color-scheme:light dark;font-family:var(--dsw-font-family,-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Hiragino Sans GB','Microsoft YaHei','Helvetica Neue',Helvetica,Arial,sans-serif);-webkit-font-smoothing:antialiased;-moz-osx-font-smoothing:grayscale;background:light-dark(#fafafa,#171717);color:light-dark(#222,#eee)}
body{margin:0;min-height:100dvh}
.page{display:flex;align-items:center;justify-content:center;box-sizing:border-box;min-height:100dvh;padding:max(24px,env(safe-area-inset-top)) max(16px,env(safe-area-inset-right)) max(24px,env(safe-area-inset-bottom)) max(16px,env(safe-area-inset-left))}
.card{display:flex;flex-direction:column;gap:12px;box-sizing:border-box;min-width:0;width:100%;max-width:360px}
.methods{display:grid;gap:24px}
.card:not(:has(.methods)),.methods>*{box-sizing:border-box;min-width:0;padding:24px;border:.5px solid color-mix(in srgb,currentColor 16%,transparent);border-radius:var(--dsw-radius-lg,12px);background:light-dark(#fff,#232324)}
h1{margin:0;font-size:20px;line-height:1.3;font-weight:500}
p{margin:0;font-size:14px;line-height:1.5;overflow-wrap:anywhere}
.description,.hint,.pairHint{color:color-mix(in srgb,currentColor 72%,transparent)}
.tokenForm{display:flex;flex-direction:column;gap:12px;min-width:0}
.tokenForm h2{margin:0;font-size:14px;line-height:1.5;font-weight:500}
.tokenForm label{font:inherit;color:inherit}
input,button{box-sizing:border-box;min-width:0;min-height:44px;padding:8px 12px;font:inherit;font-size:14px;line-height:1.5;border-radius:8px}
input{width:100%;line-height:22px;color:inherit;background:light-dark(#fafafa,#1b1b1c);border:.5px solid color-mix(in srgb,currentColor 16%,transparent);outline:none}
input::placeholder{color:var(--dsw-alias-label-caption,light-dark(#adb2b8,#81858c));opacity:1}
input:focus{border-color:var(--dsw-alias-state-business-primary,light-dark(#4176e6,#7aaaff))}
input[aria-invalid='true']{border:1px solid light-dark(#ec1313,#f25a5a)}
.error{font-size:13px;line-height:1.5;color:light-dark(#ec1313,#f25a5a)}
.error:empty{display:none}
.notice{display:flex;flex-direction:column;gap:8px;padding:12px;border:.5px solid color-mix(in srgb,currentColor 16%,transparent);border-radius:8px;background:light-dark(#f5f5f5,#2a2a2b)}
.notice[hidden]{display:none}
.notice[data-state="error"]{color:light-dark(#a10c0c,#ffb3b3);border-color:light-dark(#f5b5b5,#8c3030);background:light-dark(#fff3f3,#381e1e)}
.notice a{padding:0;font-size:13px}
button{cursor:pointer;font-weight:500;color:light-dark(#fff,#222);background:light-dark(#222,#eee);border:0}
button:disabled{cursor:wait;opacity:.6}
a{color:inherit;text-underline-offset:3px;padding:8px 0;font-size:14px;line-height:1.5}
button:focus-visible,a:focus-visible{outline:2px solid currentColor;outline-offset:2px}
@media(hover:hover){button:not(:disabled):hover{background:light-dark(#3c3c3d,#d4d4d4)}}
@media(pointer:coarse){input{font-size:16px;line-height:24px}}
'''

配对样式='''
.pairing{display:flex;flex-direction:column;gap:12px;min-width:0;font-size:13px;line-height:1.5}
.pairPanel{display:flex;flex-direction:column;gap:12px}
.pairPanel[hidden]{display:none}
.pairTitle{margin:0;font-size:14px;font-weight:500}
.pairMessage,.pairCountdown{margin:0;color:var(--dsw-alias-label-secondary,color-mix(in srgb,currentColor 72%,transparent))}
.pairCountdown{flex:none;font-variant-numeric:tabular-nums;white-space:nowrap}
.pairMessage{min-width:0;overflow-wrap:anywhere}
.pairMessage[role='alert'],.pairPanel[data-state='denied'] .pairMessage,.pairPanel[data-state='expired'] .pairMessage{grid-column:1/-1;padding:12px;border:.5px solid color-mix(in srgb,var(--dsh-pairing-banner-color) 40%,transparent);border-radius:var(--dsw-radius-lg,12px);color:var(--dsw-alias-label-primary,light-dark(#222,#eee));line-height:20px}
.pairMessage[role='alert']{--dsh-pairing-banner-color:var(--dsw-alias-state-error-primary,light-dark(#ec1313,#f25a5a));background:color-mix(in srgb,var(--dsh-pairing-banner-color) 10%,transparent)}
.pairPanel[data-state='denied'] .pairMessage,.pairPanel[data-state='expired'] .pairMessage{--dsh-pairing-banner-color:var(--dsw-alias-state-warn-primary,light-dark(#bd720b,#e7a53c));background:var(--dsw-alias-state-warn-tertiary,color-mix(in srgb,var(--dsh-pairing-banner-color) 10%,transparent))}
.pairCode{padding:8px 0;text-align:center;font-family:var(--ds-font-family-code,ui-monospace,SFMono-Regular,monospace);font-size:24px;font-weight:500;letter-spacing:3px;overflow-wrap:anywhere;color:var(--dsw-alias-label-primary,light-dark(#222,#eee))}
.pairFeedback{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:8px}
.pairCountdown{grid-column:2}
.pairButton{box-sizing:border-box;min-height:44px;padding:8px 12px;font:inherit;font-weight:500;border:.5px solid var(--dsw-alias-border-l2,color-mix(in srgb,currentColor 16%,transparent));border-radius:var(--dsw-radius-sm,8px);color:var(--dsw-alias-label-primary,light-dark(#222,#eee));background:var(--dsw-alias-bg-layer-1,light-dark(#fff,#232324));cursor:pointer}
.pairButton:disabled{cursor:default}
.pairButton:disabled:not(.pairPrimary){color:var(--dsw-alias-label-tertiary,color-mix(in srgb,currentColor 48%,transparent))}
.pairButton:focus-visible{outline-style:solid;outline-offset:2px}
.pairPrimary{font-size:14px;line-height:1.5;color:var(--dsw-alias-label-primary-foreground,light-dark(#fff,#222));background:var(--dsw-alias-button-primary-fill,light-dark(#222,#eee));border:0}
@media(hover:hover){.pairButton:hover:not(:disabled){background:var(--dsw-alias-interactive-bg-hover,light-dark(#f5f5f5,#303031))}.pairPrimary:hover:not(:disabled){background:var(--dsw-alias-button-primary-hover,light-dark(#3c3c3d,#d4d4d4))}}
'''

################################  界面文字  ################################

################################  小工具  ################################

def 取令牌(原文:str)->str|None:
    '把粘贴内容收成 43 位令牌；整段是网址时取唯一的 token 查询参数'
    文本=原文.strip()
    if 令牌模式.fullmatch(文本) is not None:
        return 文本
    try:
        拆=urlsplit(文本)
    except ValueError:
        return None
    if 拆.scheme=='' or 拆.netloc=='':
        return None
    值=parse_qs(拆.query,keep_blank_values=True).get('token') or []
    if len(值)==1 and 令牌模式.fullmatch(值[0]) is not None:
        return 值[0]
    return None

################################  页面入口  ################################

def 画不可用页(窗口:object):
    '插件已拆时仍然交一张 200 的桥页面，不碰任何已拆状态'
    文档=窗口.document
    根=文档.创建元素(main(
        {'class':'page'},
        section({'class':'card'},h1({},'远程登录已不可用')),
    ))
    文档.title='远程登录已不可用'
    文档.body.替换全部子节点()
    文档.body.追加子节点(根)

def 渲染登录页(窗口:object,服务实例:远程连接,安全:bool):
    '桥页面入口：已认证回应用，否则画出令牌与配对两种登录方式'
    if 服务实例.已停:
        画不可用页(窗口)
        return
    请求信息=获取请求信息(窗口)
    头表=请求信息.get('头') if isinstance(请求信息,dict) else None
    小写头={str(键).lower():值 for 键,值 in 头表.items()} if isinstance(头表,dict) else {}
    网址=请求信息.get('网址') if isinstance(请求信息,dict) else ''
    二维码=是二维码登录(网址)
    if (
        服务实例.认证 is not None
        and 服务实例.认证.已认证({'headers':小写头},安全)
        and not 二维码
    ):
        窗口.location.href='/'
        return
    位置=窗口.location
    源=str(位置.origin)
    搜索=str(位置.search or '')
    锚=str(位置.hash or '')
    占位=f'{源}/?token=xxx'
    令牌可用=服务实例.令牌登录网址(
        服务实例.拥有者.webApp.getAdvertisedUrl()
    ) is not None

    #令牌段
    令牌段=div(
        {'id':'token-form','class':'tokenForm','aria-labelledby':'token-title'},
        h2({'id':'token-title'},label({'id':'token-label','for':'token'},'输入登录令牌或链接')),
        p({'id':'token-hint','class':'hint'},'在已登录设备的「设置 → 远程连接」中复制链接，粘贴到此处'),
        input({
            'id':'token',
            'type':'password',
            'name':'token',
            'placeholder':占位,
            'required':True,
            'autocomplete':'off',
            'autocapitalize':'off',
            'autocorrect':'off',
            'spellcheck':'false',
            'aria-describedby':'token-hint token-error',
        }),
        p({'id':'token-error','class':'error','role':'alert'}),
        button({'id':'token-submit','type':'button'},'继续'),
    )

    #配对面
    配对面=section(
        {'id':'pairing','class':'pairing','aria-labelledby':'auth-pair-title'},
        h2({'id':'auth-pair-title','class':'pairTitle'},'配对此设备'),
        p({'class':'pairHint'},'申请后，在另一台已登录设备的“设置 → 远程连接”核对配对码并批准，此设备将自动登录。'),
        code({
            'id':'auth-pair-code',
            'class':'pairCode',
            'aria-label':'配对码',
            'hidden':True,
        }),
        button({
            'id':'auth-pair-request',
            'type':'button',
            'class':'pairButton pairPrimary',
        },'申请配对'),
        button({
            'id':'auth-pair-cancel',
            'type':'button',
            'class':'pairButton',
            'hidden':True,
        },'取消申请'),
        div(
            {'id':'auth-pair-panel','class':'pairPanel','hidden':True},
            div(
                {'class':'pairFeedback'},
                p({'id':'auth-pair-message','class':'pairMessage','role':'status'}),
                p({
                    'id':'auth-pair-countdown',
                    'class':'pairCountdown',
                    'role':'timer',
                    'aria-live':'off',
                    'hidden':True,
                }),
            ),
        ),
    )
    方法=div({'class':'methods'},令牌段,配对面) if 令牌可用 else div({'class':'methods'},配对面)
    根=main(
        {'class':'page'},
        section(
            {'class':'card','aria-labelledby':'title'},
            h1({'id':'title'},'连接到此 Host'),
            p({'id':'description','class':'description'},'请用以下任意方式验证登录'),
            div(
                {'id':'qr-notice','class':'notice','hidden':True},
                p({'id':'qr-status','role':'status'}),
                a({'id':'open','href':'/','hidden':True},'打开应用'),
            ),
            方法,
        ),
    )
    文档=窗口.document
    文档.title='连接到此 Host'
    文档.documentElement.lang='zh'
    文档.body.替换全部子节点()
    文档.body.追加子节点(根)
    输入框=文档.按ID查询元素('token')
    错误文本=文档.按ID查询元素('token-error')
    提交钮=文档.按ID查询元素('token-submit')
    公告=文档.按ID查询元素('qr-notice')
    公告文本=文档.按ID查询元素('qr-status')
    打开链接=文档.按ID查询元素('open')

    #令牌登录
    def 清错误(事件:object=None):
        '改输入时收起上一次错误'
        错误文本.替换全部子节点()
        输入框.removeAttribute('aria-invalid')

    def 提交令牌(事件:object=None):
        '读输入框，校验通过就带令牌回应用'
        原文=输入框.value
        令牌=取令牌('' if 原文==None else str(原文))
        if 令牌 is None:
            错误文本.替换全部子节点(text('此登录令牌无效或已过期，请粘贴新的令牌后重试'))
            输入框.setAttribute('aria-invalid','true')
            return
        错误文本.替换全部子节点()
        输入框.removeAttribute('aria-invalid')
        窗口.location.href='/?token='+quote(令牌,safe='')

    if 输入框!=None:
        输入框.addEventListener('input',清错误)
        提交钮.addEventListener('click',提交令牌)

    #二维码登录
    def 公告错误(文本:str,允许打开:bool=False):
        '二维码兑换失败时写公告'
        公告.hidden=False
        公告.setAttribute('data-state','error')
        公告文本.替换全部子节点(text(文本))
        公告文本.setAttribute('role','alert')
        打开链接.hidden=not 允许打开

    模式=parse_qs(搜索[1:] if 搜索.startswith('?') else 搜索,keep_blank_values=True).get('login') or []
    令牌=锚[1:] if 锚.startswith('#') else 锚
    if 模式==['qr'] or 令牌!='':
        公告.hidden=False
        if 令牌模式.fullmatch(令牌) is None:
            公告错误('此二维码无效、已过期或已使用，请在已登录的设备上生成新的二维码，或使用其他登录方式')
        else:
            公告文本.替换全部子节点(text('正在登录…'))
            公告文本.setAttribute('role','status')

            def 兑换应答(应答:object):
                '按兑换状态决定跳转或错误文本'
                状态=应答.status
                if 状态==204:
                    窗口.location.href='/'
                elif 状态==410:
                    公告错误('此二维码无效、已过期或已使用，请在已登录的设备上生成新的二维码，或使用其他登录方式')
                elif 状态==403:
                    公告错误('此地址不允许扫码登录，请使用其他登录方式，或联系 Host 管理者检查访问设置')
                elif 状态==503:
                    公告错误('扫码登录暂不可用，请使用其他登录方式，或联系 Host 管理者')
                else:
                    公告错误('扫码登录失败，请使用其他登录方式，或在已登录的设备上生成新的二维码')

            def 兑换失败(_错误:object=None):
                '网络层失败时允许手动打开应用'
                公告错误('无法确认扫码登录结果，请检查网络并打开应用确认，或使用其他登录方式',True)

            选项=js容器({
                'method':'POST',
                'credentials':'same-origin',
                'cache':'no-store',
                'redirect':'error',
                'headers':{'content-type':'text/plain'},
                'body':令牌,
            })
            窗口.fetch('/?login=qr',选项).then(兑换应答).catch(兑换失败)

    #配对申请
    会话=配对会话(
        窗口,
        服务实例.配置.配对,
        服务实例.已停,
        服务实例.拥有者.日志,
        源,
        小写头.get('cookie'),
    )
    with 服务实例.页面会话锁:
        服务实例.页面会话.add(会话)
    会话.开始()
    会话.等待结束()
    with 服务实例.页面会话锁:
        服务实例.页面会话.discard(会话)
