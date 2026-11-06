package ph.edu.ub.atrium

import android.content.Context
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

class TokenStore(context: Context) {
    private val prefs = context.getSharedPreferences("atrium", Context.MODE_PRIVATE)

    fun token(): String? = prefs.getString("token", null)?.takeIf { it.isNotBlank() }

    fun server(): String = prefs.getString("server", "http://10.0.2.2:8000") ?: "http://10.0.2.2:8000"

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

    private fun request(method: String, path: String, body: JSONObject?, auth: Boolean): JSONObject {
        val connection = (URL(store.server() + path).openConnection() as HttpURLConnection).apply {
            requestMethod = method
            connectTimeout = 8000
            readTimeout = 8000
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

private fun sessionFrom(json: JSONObject) = Session(
    kind = json.getString("kind"),
    name = json.getString("name"),
    email = json.optString("email").takeIf { it.isNotBlank() && it != "null" },
    role = json.getString("role"),
    downloadLimit = json.getInt("download_limit"),
    downloadsRemaining = json.getInt("downloads_remaining"),
    limitScope = json.getString("limit_scope"),
)
