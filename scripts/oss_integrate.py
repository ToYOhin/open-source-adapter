#!/usr/bin/env python3
"""
oss_integrate.py: 自动生成开源库适配层模板。

用法:
    python oss_integrate.py --project <path> --language <ts|js|py|go|rs> --package <name> --adapter-name <name> [--out-dir <dir>]

示例:
    python oss_integrate.py --project . --language ts --package axios --adapter-name http-client
    python oss_integrate.py --project . --language py --package requests --adapter-name http-client --out-dir src/adapters
"""

import argparse
import re
import sys
from pathlib import Path


TEMPLATES = {
    "ts": {
        "ext": "ts",
        "interface": '''export interface {AdapterName}Config {{
  baseURL?: string;
  timeout?: number;
  headers?: Record<string, string>;
}}

export interface {AdapterName}Error {{
  code: string;
  message: string;
  status?: number;
}}

export interface {AdapterName}Response<T> {{
  data: T;
  status: number;
  headers: Record<string, string>;
}}
''',
        "impl": '''import {packageName} from "{packageName}";
import type {{
  {AdapterName}Config,
  {AdapterName}Error,
  {AdapterName}Response,
}} from "./{fileName}";

function toAdapterError(err: unknown): {AdapterName}Error {{
  if (err && typeof err === "object") {{
    const e = err as any;
    return {{
      code: e.code || "UNKNOWN",
      message: e.message || String(err),
      status: e.response?.status,
    }};
  }}
  return {{ code: "UNKNOWN", message: String(err) }};
}}

export class {AdapterName}Impl {{
  private client: ReturnType<typeof {packageName}.create>;

  constructor(config: {AdapterName}Config = {{}}) {{
    this.client = {packageName}.create({{
      baseURL: config.baseURL,
      timeout: config.timeout,
      headers: config.headers,
    }});
  }}

  async get<T>(url: string): Promise<{AdapterName}Response<T>> {{
    try {{
      const res = await this.client.get<T>(url);
      return {{
        data: res.data,
        status: res.status,
        headers: res.headers as Record<string, string>,
      }};
    }} catch (err) {{
      throw toAdapterError(err);
    }}
  }}

  async post<T>(url: string, body: unknown): Promise<{AdapterName}Response<T>> {{
    try {{
      const res = await this.client.post<T>(url, body);
      return {{
        data: res.data,
        status: res.status,
        headers: res.headers as Record<string, string>,
      }};
    }} catch (err) {{
      throw toAdapterError(err);
    }}
  }}
}}
''',
        "test": '''import {{ {AdapterName}Impl }} from "./{fileName}";

describe("{AdapterName} adapter", () => {{
  it("should instantiate with default config", () => {{
    const client = new {AdapterName}Impl();
    expect(client).toBeDefined();
  }});

  it("should instantiate with custom config", () => {{
    const client = new {AdapterName}Impl({{
      baseURL: "https://api.example.com",
      timeout: 5000,
    }});
    expect(client).toBeDefined();
  }});
}});
''',
    },
    "js": {
        "ext": "js",
        "interface": '''/**
 * @typedef {{Object}} {AdapterName}Config
 * @property {{string}} [baseURL]
 * @property {{number}} [timeout]
 * @property {{Record<string, string>}} [headers]
 */

/**
 * @typedef {{Object}} {AdapterName}Error
 * @property {{string}} code
 * @property {{string}} message
 * @property {{number}} [status]
 */

/**
 * @typedef {{Object}} {AdapterName}Response
 * @property {{T}} data
 * @property {{number}} status
 * @property {{Record<string, string>}} headers
 * @template T
 */
''',
        "impl": '''const {packageName} = require("{packageName}");

/**
 * @param {{unknown}} err
 * @returns {{import("./{fileName}").{AdapterName}Error}}
 */
function toAdapterError(err) {{
  if (err && typeof err === "object") {{
    return {{
      code: err.code || "UNKNOWN",
      message: err.message || String(err),
      status: err.response?.status,
    }};
  }}
  return {{ code: "UNKNOWN", message: String(err) }};
}}

class {AdapterName}Impl {{
  /**
   * @param {{import("./{fileName}").{AdapterName}Config}} [config]
   */
  constructor(config = {{}}) {{
    this.client = {packageName}.create({{
      baseURL: config.baseURL,
      timeout: config.timeout,
      headers: config.headers,
    }});
  }}

  /**
   * @template T
   * @param {{string}} url
   * @returns {{Promise<import("./{fileName}").{AdapterName}Response<T>>}}
   */
  async get(url) {{
    try {{
      const res = await this.client.get(url);
      return {{
        data: res.data,
        status: res.status,
        headers: res.headers,
      }};
    }} catch (err) {{
      throw toAdapterError(err);
    }}
  }}

  /**
   * @template T
   * @param {{string}} url
   * @param {{unknown}} body
   * @returns {{Promise<import("./{fileName}").{AdapterName}Response<T>>}}
   */
  async post(url, body) {{
    try {{
      const res = await this.client.post(url, body);
      return {{
        data: res.data,
        status: res.status,
        headers: res.headers,
      }};
    }} catch (err) {{
      throw toAdapterError(err);
    }}
  }}
}}

module.exports = {{ {AdapterName}Impl }};
''',
        "test": '''const {{ {AdapterName}Impl }} = require("./{fileName}");

describe("{AdapterName} adapter", () => {{
  it("should instantiate with default config", () => {{
    const client = new {AdapterName}Impl();
    expect(client).toBeDefined();
  }});
}});
''',
    },
    "py": {
        "ext": "py",
        "interface": '''from typing import Protocol, TypeVar, Optional, Dict, Any

T = TypeVar("T")


class {AdapterName}Config(Protocol):
    base_url: Optional[str]
    timeout: Optional[int]
    headers: Optional[Dict[str, str]]


class {AdapterName}Error(Exception):
    def __init__(self, code: str, message: str, status: Optional[int] = None):
        self.code = code
        self.status = status
        super().__init__(message)


class {AdapterName}Response(Protocol[T]):
    data: T
    status: int
    headers: Dict[str, str]


class {AdapterName}(Protocol):
    def get(self, url: str) -> {AdapterName}Response[Any]: ...
    def post(self, url: str, body: Any) -> {AdapterName}Response[Any]: ...
''',
        "impl": '''from typing import Any, Optional, Dict
import {packageName}

from .{fileName} import {AdapterName}Error


class {AdapterName}Impl:
    def __init__(
        self,
        base_url: Optional[str] = None,
        timeout: Optional[int] = None,
        headers: Optional[Dict[str, str]] = None,
    ):
        self._session = {packageName}.Session()
        if base_url:
            self._session.base_url = base_url  # type: ignore
        if headers:
            self._session.headers.update(headers)
        self._timeout = timeout or 30

    def _request(self, method: str, url: str, **kwargs: Any) -> Any:
        try:
            resp = self._session.request(method, url, timeout=self._timeout, **kwargs)
            resp.raise_for_status()
            return {{
                "data": resp.json(),
                "status": resp.status_code,
                "headers": dict(resp.headers),
            }}
        except {packageName}.exceptions.HTTPError as e:
            raise {AdapterName}Error(
                code="HTTP_ERROR",
                message=str(e),
                status=e.response.status_code if e.response else None,
            )
        except {packageName}.exceptions.RequestException as e:
            raise {AdapterName}Error(code="REQUEST_ERROR", message=str(e))

    def get(self, url: str) -> Any:
        return self._request("GET", url)

    def post(self, url: str, body: Any) -> Any:
        return self._request("POST", url, json=body)
''',
        "test": '''import pytest
from .{fileName} import {AdapterName}Impl, {AdapterName}Error


def test_default_config():
    client = {AdapterName}Impl()
    assert client is not None


def test_custom_config():
    client = {AdapterName}Impl(base_url="https://api.example.com", timeout=10)
    assert client is not None
''',
    },
    "go": {
        "ext": "go",
        "preamble": '''package {packageName}

import (
	"context"
	"encoding/json"
	"net/http"
	"time"
)

''',
        "interface": '''type {AdapterName}Config struct {{
	BaseURL string
	Timeout int
	Headers map[string]string
}}

type {AdapterName}Error struct {{
	Code    string
	Message string
	Status  int
}}

func (e *{AdapterName}Error) Error() string {{
	return e.Message
}}

type {AdapterName}Response struct {{
	Data    any
	Status  int
	Headers map[string]string
}}

type {AdapterName} interface {{
	Get(ctx context.Context, url string) (*{AdapterName}Response, error)
	Post(ctx context.Context, url string, body any) (*{AdapterName}Response, error)
}}
''',
        "impl": '''type {AdapterName}Impl struct {{
	client  *http.Client
	config  {AdapterName}Config
}}

func New{AdapterName}Impl(config {AdapterName}Config) *{AdapterName}Impl {{
	return &{AdapterName}Impl{{
		client: &http.Client{{Timeout: time.Duration(config.Timeout) * time.Second}},
		config: config,
	}}
}}

func (a *{AdapterName}Impl) doRequest(ctx context.Context, method, url string, body any) (*{AdapterName}Response, error) {{
	req, err := http.NewRequestWithContext(ctx, method, url, nil)
	if err != nil {{
		return nil, &{AdapterName}Error{{Code: "REQUEST_ERROR", Message: err.Error()}}
	}}
	for k, v := range a.config.Headers {{
		req.Header.Set(k, v)
	}}

	resp, err := a.client.Do(req)
	if err != nil {{
		return nil, &{AdapterName}Error{{Code: "HTTP_ERROR", Message: err.Error()}}
	}}
	defer resp.Body.Close()

	var data any
	if err := json.NewDecoder(resp.Body).Decode(&data); err != nil {{
		data = nil
	}}

	return &{AdapterName}Response{{
		Data:    data,
		Status:  resp.StatusCode,
		Headers: map[string]string{{}},
	}}, nil
}}

func (a *{AdapterName}Impl) Get(ctx context.Context, url string) (*{AdapterName}Response, error) {{
	return a.doRequest(ctx, "GET", url, nil)
}}

func (a *{AdapterName}Impl) Post(ctx context.Context, url string, body any) (*{AdapterName}Response, error) {{
	return a.doRequest(ctx, "POST", url, body)
}}
''',
        "test": '''package {packageName}

import (
	"testing"
)

func TestNew{AdapterName}Impl(t *testing.T) {{
	impl := New{AdapterName}Impl({AdapterName}Config{{BaseURL: "https://api.example.com", Timeout: 5}})
	if impl == nil {{
		t.Fatal("expected non-nil impl")
	}}
}}
''',
    },
    "rs": {
        "ext": "rs",
        "interface": '''use std::collections::HashMap;

#[derive(Debug, Clone)]
pub struct {AdapterName}Config {{
    pub base_url: Option<String>,
    pub timeout: Option<u64>,
    pub headers: Option<HashMap<String, String>>,
}}

#[derive(Debug)]
pub struct {AdapterName}Error {{
    pub code: String,
    pub message: String,
    pub status: Option<u16>,
}}

impl std::fmt::Display for {AdapterName}Error {{
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {{
        write!(f, "{{}}: {{}}", self.code, self.message)
    }}
}}

impl std::error::Error for {AdapterName}Error {{}}

#[derive(Debug)]
pub struct {AdapterName}Response<T> {{
    pub data: T,
    pub status: u16,
    pub headers: HashMap<String, String>,
}}

pub trait {AdapterName} {{
    async fn get<T>(&self, url: &str) -> Result<{AdapterName}Response<T>, {AdapterName}Error>;
    async fn post<T>(&self, url: &str, body: &str) -> Result<{AdapterName}Response<T>, {AdapterName}Error>;
}}
''',
        "impl": '''use std::collections::HashMap;
use crate::{{{AdapterName}, {AdapterName}Config, {AdapterName}Error, {AdapterName}Response}};

pub struct {AdapterName}Impl {{
    config: {AdapterName}Config,
}}

impl {AdapterName}Impl {{
    pub fn new(config: {AdapterName}Config) -> Self {{
        Self {{ config }}
    }}
}}

#[async_trait::async_trait]
impl {AdapterName} for {AdapterName}Impl {{
    async fn get<T>(&self, url: &str) -> Result<{AdapterName}Response<T>, {AdapterName}Error> {{
        // TODO: implement using your HTTP client of choice (reqwest, hyper, etc.)
        todo!("implement GET request")
    }}

    async fn post<T>(&self, url: &str, body: &str) -> Result<{AdapterName}Response<T>, {AdapterName}Error> {{
        // TODO: implement using your HTTP client of choice
        todo!("implement POST request")
    }}
}}
''',
        "test": '''#[cfg(test)]
mod tests {{
    use super::*;

    #[test]
    fn test_new_impl() {{
        let config = {AdapterName}Config {{
            base_url: Some("https://api.example.com".to_string()),
            timeout: Some(5),
            headers: None,
        }};
        let impl_ = {AdapterName}Impl::new(config);
        // Just verify it compiles; integration tests go in tests/ directory
    }}
}}
''',
    },
}


def to_pascal_case(s: str) -> str:
    """Convert kebab-case or snake_case to PascalCase."""
    return "".join(word.capitalize() for word in re.split(r"[-_]", s))


def to_snake_case(s: str) -> str:
    """Convert kebab-case to snake_case."""
    return s.replace("-", "_")


def generate_adapter(language: str, package: str, adapter_name: str) -> dict[str, str]:
    tmpl = TEMPLATES.get(language)
    if not tmpl:
        raise ValueError(f"Unsupported language: {language}. Supported: {list(TEMPLATES.keys())}")
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*(?:[-_][A-Za-z0-9]+)*", adapter_name):
        raise ValueError("adapter-name must start with a letter and contain only letters, digits, single hyphens or underscores")
    if adapter_name.casefold() in {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}:
        raise ValueError("adapter-name cannot be a reserved Windows filename")
    go_keywords = set("break default func interface select case defer go map struct chan else goto package switch const fallthrough if range type continue for import return var".split())
    if language == "go" and (not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", package) or package == "_" or package in go_keywords):
        raise ValueError("Go --package must be a local package identifier, not a keyword or module import path")

    pascal = to_pascal_case(adapter_name)
    snake = to_snake_case(adapter_name)
    file_name = snake
    ext = tmpl["ext"]

    ctx = {
        "AdapterName": pascal,
        "adapterName": snake,
        "fileName": file_name,
        "packageName": package,
    }

    def render(t: str) -> str:
        return t.format(**ctx)

    return {
        f"{file_name}.{ext}": render(tmpl.get("preamble", "")) + render(tmpl["interface"]) + "\n" + render(tmpl["impl"]),
        f"{file_name}_test.{ext}": render(tmpl["test"]),
    }


def main():
    parser = argparse.ArgumentParser(description="Generate adapter layer template for an open-source library")
    parser.add_argument("--project", required=True, help="Project root directory")
    parser.add_argument("--language", required=True, choices=["ts", "js", "py", "go", "rs"], help="Target language")
    parser.add_argument("--package", required=True, help="Open-source package name to wrap")
    parser.add_argument("--adapter-name", required=True, help="Name for the adapter (kebab-case recommended)")
    parser.add_argument("--out-dir", default="src/adapters", help="Output directory relative to project root")
    parser.add_argument("--force", action="store_true", help="Replace existing generated files (never follow file symlinks)")
    args = parser.parse_args()

    try:
        files = generate_adapter(args.language, args.package, args.adapter_name)
        project = Path(args.project).resolve(strict=True)
        if not project.is_dir():
            raise ValueError("--project must be an existing directory")
        if Path(args.out_dir).is_absolute():
            raise ValueError("--out-dir must be relative to the project root")
        out_dir = (project / args.out_dir).resolve()
        if not out_dir.is_relative_to(project):
            raise ValueError("--out-dir must stay inside the project root")

        # Preflight every destination before creating any file, including symlink targets.
        destinations = [(out_dir / filename, content) for filename, content in files.items()]
        for filepath, _ in destinations:
            if filepath.is_symlink() or not filepath.resolve().is_relative_to(project):
                raise ValueError(f"Refusing unsafe output path: {filepath}")
            if filepath.exists() and (not args.force or not filepath.is_file()):
                raise ValueError(f"Output already exists: {filepath}; use --force to replace a regular file")

        out_dir.mkdir(parents=True, exist_ok=True)
        for filepath, content in destinations:
            with filepath.open("w" if args.force else "x", encoding="utf-8") as f:
                f.write(content)
            print(f"Generated: {filepath}")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    print(f"\nNext steps:")
    print(f"  1. Review the generated files in {out_dir}")
    print(f"  2. Implement TODOs in the adapter implementation")
    print(f"  3. Run tests: cd {args.project} && <test-command>")
    print(f"  4. Import the adapter in your business code, not the raw {args.package} package")


if __name__ == '__main__':
    import oss_cli
    sys.argv.insert(1, 'integrate')
    oss_cli.main()


