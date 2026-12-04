---
name: google-flow-image
description: Generate an image in Google Flow from a prompt in this conversation. Use when the user asks to create, render, or visualize an image with Google Flow.
---

# Generate an image with Google Flow

When the user asks for an image:

1. Check whether a connected tool is available that can generate images with Google Flow, such as `google_flow_generate_image`.
2. If no such tool is available, explain that the skill needs a Google Flow MCP/API integration configured before it can generate images. Do not claim an image was generated.
3. Turn the user's request into a clear image-generation prompt. Keep the requested subject, style, composition, and important details. Add only helpful visual specifics; don't change the user's intent.
4. If the tool supports options, pass through requested aspect ratio, style, and reference images. Ask a brief clarifying question only when a missing detail would materially change the result.
5. Call the connected image-generation tool with the prompt and requested options.
6. Return the resulting image or its link, plus a short confirmation. If generation fails, report the error and do not imply success.

## Tool and credential rules

- Use only a Google Flow integration the user has configured and authorized.
- Never ask the user to paste passwords, browser cookies, or private session tokens into chat.
- Do not use unofficial browser-session scraping or claim that a third-party service is an official Google API.
- If the integration is missing or its required settings are unknown, explain what must be configured rather than guessing an endpoint or request format.
