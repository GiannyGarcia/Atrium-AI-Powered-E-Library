package ph.edu.ub.atrium

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import java.io.BufferedReader
import java.io.OutputStreamWriter
import java.net.HttpURLConnection
import java.net.URL

data class Session(
    val kind: String,
    val name: String,
    val email: String?,
    val role: String,
    val downloadLimit: Int,
    val downloadsRemaining: Int,
    val limitScope: String,
)

data class CatalogSummary(val bookCount: Int, val target: Int, val status: String)

data class AgentTool(val name: String, val purpose: String)

data class AgentPlan(val rule: String, val tools: List<AgentTool>)

data class Book(
    val id: Int,
    val title: String,
    val author: String,
    val category: String,
    val description: String,
)

class TokenStore(context: Context) {
    private val prefs = context.getSharedPreferences("atrium", Context.MODE_PRIVATE)

    fun token(): String? = prefs.getString("token", null)?.takeIf { it.isNotBlank() }

    fun server(): String {
        val saved = prefs.getString("server", null)?.trim()?.trimEnd('/')
        if (saved.isNullOrBlank() || saved.startsWith("http://10.0.2.2") || saved.startsWith("http://127.0.0.1")) {
            return "https://atrium.wasmer.app"
        }
        return saved
    }

    fun save(token: String?, server: String) {
        prefs.edit().putString("token", token).putString("server", server.trim().trimEnd('/')).apply()
    }

    fun clearToken() {
        prefs.edit().remove("token").apply()
    }
}

class ApiClient(private val store: TokenStore) {
    fun login(email: String, password: String): String {
        val body = JSONObject().put("email", email).put("password", password)
        return post("/api/auth/login", body, auth = false).getString("token")
    }

    fun register(name: String, email: String, password: String): String {
        val body = JSONObject().put("name", name).put("email", email).put("password", password)
        return post("/api/auth/register", body, auth = false).getString("token")
    }

    fun guest(): String = post("/api/auth/guest", null, auth = false).getString("token")

    fun logout() {
        post("/api/auth/logout", null, auth = true)
    }

    fun me(): Session = sessionFrom(get("/api/me"))

    fun summary(): CatalogSummary {
        val json = get("/api/catalog/summary")
        return CatalogSummary(
            bookCount = json.getInt("book_count"),
            target = json.getInt("target"),
            status = json.getString("status"),
        )
    }

    fun search(query: String, category: String = ""): Pair<List<Book>, List<String>> {
        val json = get("/api/books?q=${encode(query)}&category=${encode(category)}")
        return booksFrom(json.getJSONArray("books")) to stringsFrom(json.getJSONArray("categories"))
    }

    fun book(id: Int): Book = bookFrom(get("/api/books/$id"))

    fun library(): List<Book> = booksFrom(get("/api/library").getJSONArray("books"))

    fun favorites(): List<Book> = booksFrom(get("/api/favorites").getJSONArray("books"))

    fun saveLibrary(id: Int) {
        post("/api/library", JSONObject().put("book_id", id), auth = true)
    }

    fun saveFavorite(id: Int) {
        post("/api/favorites", JSONObject().put("book_id", id), auth = true)
    }

    fun agentSearch(query: String): List<Book> {
        val json = post("/api/agent/search", JSONObject().put("query", query), auth = true)
        return booksFrom(json.getJSONArray("books"))
    }

    fun agentOpen(id: Int): Book = bookFrom(post("/api/agent/book", JSONObject().put("book_id", id), auth = true))

    fun agentSave(id: Int) {
        post("/api/agent/save", JSONObject().put("book_id", id).put("confirmed", true), auth = true)
    }

    fun agentAsk(message: String, history: JSONArray): JSONObject {
        val body = JSONObject().put("message", message).put("history", history)
        return request("POST", "/api/agent/ask", body, auth = true, timeout = 40000)
    }

    fun download(id: Int): ByteArray {
        val connection = (URL(store.server() + "/api/books/$id/file").openConnection() as HttpURLConnection).apply {
            requestMethod = "GET"
            connectTimeout = 20000
            readTimeout = 30000
            setRequestProperty("Authorization", "Bearer ${store.token().orEmpty()}")
        }
        try {
            val status = connection.responseCode
            val stream = if (status in 200..299) connection.inputStream else connection.errorStream
            val bytes = stream?.readBytes() ?: byteArrayOf()
            if (status !in 200..299) {
                val detail = try {
                    JSONObject(bytes.toString(Charsets.UTF_8)).optString("detail")
                } catch (_: Exception) {
                    ""
                }
                throw ApiException(detail.ifBlank { "Download failed." })
            }
            return bytes
        } catch (error: ApiException) {
            throw error
        } catch (_: Exception) {
            throw ApiException("Cannot reach the Atrium API. Check the server address and try again.")
        } finally {
            connection.disconnect()
        }
    }

    fun plan(): AgentPlan {
        val json = get("/api/agent/plan")
        val tools = json.getJSONArray("tools")
        return AgentPlan(
            rule = json.getString("rule"),
            tools = List(tools.length()) { index ->
                val tool = tools.getJSONObject(index)
                AgentTool(tool.getString("name"), tool.getString("purpose"))
            },
        )
    }

    private fun get(path: String): JSONObject = request("GET", path, null, auth = true)

    private fun post(path: String, body: JSONObject?, auth: Boolean): JSONObject =
        request("POST", path, body, auth)

    private fun request(method: String, path: String, body: JSONObject?, auth: Boolean, timeout: Int = 20000): JSONObject {
        val connection = (URL(store.server() + path).openConnection() as HttpURLConnection).apply {
            requestMethod = method
            connectTimeout = 20000
            readTimeout = timeout
            setRequestProperty("Accept", "application/json")
            if (auth) setRequestProperty("Authorization", "Bearer ${store.token().orEmpty()}")
            if (body != null) {
                doOutput = true
                setRequestProperty("Content-Type", "application/json")
            }
        }

        try {
            if (body != null) {
                OutputStreamWriter(connection.outputStream).use { it.write(body.toString()) }
            }
            val status = connection.responseCode
            val stream = if (status in 200..299) connection.inputStream else connection.errorStream
            val text = stream?.bufferedReader()?.use(BufferedReader::readText).orEmpty()
            val json = if (text.isBlank()) JSONObject() else JSONObject(text)
            if (status !in 200..299) {
                throw ApiException(json.optString("detail", "The Atrium API rejected the request."))
            }
            return json
        } catch (error: ApiException) {
            throw error
        } catch (_: Exception) {
            throw ApiException("Cannot reach the Atrium API. Check the server address and try again.")
        } finally {
            connection.disconnect()
        }
    }
}

class ApiException(message: String) : Exception(message)

private fun encode(value: String) = java.net.URLEncoder.encode(value, "UTF-8")

private fun bookFrom(json: JSONObject) = Book(
    id = json.getInt("id"),
    title = json.getString("title"),
    author = json.getString("author"),
    category = json.optString("category"),
    description = json.optString("description"),
)

private fun booksFrom(array: JSONArray) = List(array.length()) { index -> bookFrom(array.getJSONObject(index)) }

private fun stringsFrom(array: JSONArray) = List(array.length()) { index -> array.getString(index) }

private fun sessionFrom(json: JSONObject) = Session(
    kind = json.getString("kind"),
    name = json.getString("name"),
    email = json.optString("email").takeIf { it.isNotBlank() && it != "null" },
    role = json.getString("role"),
    downloadLimit = json.getInt("download_limit"),
    downloadsRemaining = json.getInt("downloads_remaining"),
    limitScope = json.getString("limit_scope"),
)
