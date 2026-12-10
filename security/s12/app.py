from club_service.main import app as application


class SecurityHeaders:
    async def __call__(self, scope, receive, send):
        async def send_with_headers(message):
            if message['type'] == 'http.response.start':
                headers = [(key, value) for key, value in message.get('headers', [])
                           if key.lower() != b'x-content-type-options']
                message = {**message, 'headers': [*headers, (b'x-content-type-options', b'nosniff')]}
            await send(message)

        await application(scope, receive, send_with_headers)


app = SecurityHeaders()
