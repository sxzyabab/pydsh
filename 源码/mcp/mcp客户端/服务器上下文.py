'发布连接拥有的 MCP 资源与字面服务器指令'
__all__=['登记服务器上下文']

def 登记服务器上下文(上下文,服务器,连接):
    '向本组合启用的服务贡献服务器上下文。'
    def 登记资源(内部):
        '把当前世代的资源访问挂到 mcpResources'
        内部.mcpResources.登记服务器(服务器,连接.资源)
    上下文.依赖启动(['mcpResources'],登记资源)
    def 登记提示(内部):
        '把已连通服务器的指令挂到系统提示词'
        内部.systemPrompt.段落({
            'name':'mcp:'+服务器,
            'order':内部.systemPrompt.取段落序号('MCP_SERVERS'),
            'interpolate':False,#不做插值，按字面量放入
            'text':连接.指令,
        })
    上下文.依赖启动(['systemPrompt'],登记提示)
