package ph.edu.ub.atrium.ui

import android.app.Activity
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.view.WindowCompat
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import ph.edu.ub.atrium.AgentPlan
import ph.edu.ub.atrium.ApiClient
import ph.edu.ub.atrium.ApiException
import ph.edu.ub.atrium.Book
import ph.edu.ub.atrium.CatalogSummary
import ph.edu.ub.atrium.Session
import ph.edu.ub.atrium.TokenStore
import org.json.JSONArray
import org.json.JSONObject
import java.io.File

private enum class Gate { Loading, Login, Register, App }

private val tabs = listOf("Home", "Catalog", "Library", "Assistant", "Account", "About")

@Composable
fun AtriumApp(store: TokenStore) {
    val api = remember { ApiClient(store) }
    val scope = rememberCoroutineScope()
    var gate by remember { mutableStateOf(Gate.Loading) }
    var tab by remember { mutableIntStateOf(0) }
    var session by remember { mutableStateOf<Session?>(null) }
    var summary by remember { mutableStateOf<CatalogSummary?>(null) }
    var plan by remember { mutableStateOf<AgentPlan?>(null) }
    var error by remember { mutableStateOf("") }
    var server by remember { mutableStateOf(store.server()) }

    PaintBars(light = gate == Gate.App || gate == Gate.Loading)

    fun openApp(token: String) {
        store.save(token, server)
        scope.launch {
            try {
                val loaded = withContext(Dispatchers.IO) {
                    Triple(api.me(), api.summary(), api.plan())
                }
                session = loaded.first
                summary = loaded.second
                plan = loaded.third
                tab = 0
                gate = Gate.App
                error = ""
            } catch (failure: ApiException) {
                store.clearToken()
                error = failure.message ?: "Sign in failed."
                gate = Gate.Login
            }
        }
    }

    LaunchedEffect(Unit) {
        val existing = store.token()
        if (existing == null) gate = Gate.Login else openApp(existing)
    }

    when (gate) {
        Gate.Loading -> CenterMessage("Opening the room…")
        Gate.Login, Gate.Register -> AuthScreen(
            register = gate == Gate.Register,
            error = error,
            onSubmit = { name, email, password ->
                scope.launch {
                    try {
                        store.save(null, server)
                        val token = withContext(Dispatchers.IO) {
                            if (gate == Gate.Register) api.register(name, email, password) else api.login(email, password)
                        }
                        openApp(token)
                    } catch (failure: ApiException) {
                        error = failure.message ?: "Sign in failed."
                    }
                }
            },
            onGuest = {
                scope.launch {
                    try {
                        store.save(null, server)
                        val token = withContext(Dispatchers.IO) { api.guest() }
                        openApp(token)
                    } catch (failure: ApiException) {
                        error = failure.message ?: "Guest access failed."
                    }
                }
            },
            onSwitch = {
                error = ""
                gate = if (gate == Gate.Login) Gate.Register else Gate.Login
            },
        )
        Gate.App -> Room(
            api = api,
            session = session,
            summary = summary,
            plan = plan,
            tab = tab,
            onTab = { tab = it },
            onRefresh = {
                scope.launch {
                    try {
                        val loaded = withContext(Dispatchers.IO) { api.me() to api.summary() }
                        session = loaded.first
                        summary = loaded.second
                    } catch (_: ApiException) {
                    }
                }
            },
            onLogout = {
                scope.launch {
                    withContext(Dispatchers.IO) {
                        try {
                            api.logout()
                        } catch (_: ApiException) {
                        }
                    }
                    store.clearToken()
                    session = null
                    error = ""
                    gate = Gate.Login
                }
            },
            onCreateAccount = {
                store.clearToken()
                session = null
                error = ""
                gate = Gate.Register
            },
        )
    }
}

@Composable
private fun PaintBars(light: Boolean) {
    val view = LocalView.current
    SideEffect {
        val window = (view.context as Activity).window
        window.statusBarColor = if (light) android.graphics.Color.parseColor("#F4EFE6") else android.graphics.Color.parseColor("#14110E")
        window.navigationBarColor = android.graphics.Color.parseColor("#F4EFE6")
        WindowCompat.getInsetsController(window, view).apply {
            isAppearanceLightStatusBars = light
            isAppearanceLightNavigationBars = true
        }
    }
}

@Composable
private fun CenterMessage(text: String) {
    Box(Modifier.fillMaxSize().background(Paper), contentAlignment = Alignment.Center) {
        Text(text, fontFamily = Fraunces, fontStyle = FontStyle.Italic, fontSize = 28.sp, color = Ink)
    }
}

@Composable
private fun AuthScreen(
    register: Boolean,
    error: String,
    onSubmit: (String, String, String) -> Unit,
    onGuest: () -> Unit,
    onSwitch: () -> Unit,
) {
    var name by remember { mutableStateOf("") }
    var email by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }

    Column(Modifier.fillMaxSize().background(Paper).verticalScroll(rememberScrollState())) {
        Column(
            Modifier.fillMaxWidth().background(
                Brush.radialGradient(listOf(Color(0x66D4532B), Night), center = Offset(700f, 40f), radius = 520f),
            ).padding(start = 24.dp, end = 24.dp, top = 28.dp, bottom = 28.dp),
        ) {
            Box(Modifier.fillMaxWidth()) {
                Canvas(Modifier.align(Alignment.TopEnd).size(78.dp)) {
                    drawCircle(color = Color.White.copy(alpha = 0.28f), style = androidx.compose.ui.graphics.drawscope.Stroke(width = 1.5f))
                    drawCircle(color = Cinnabar, radius = size.minDimension * 0.32f)
                }
            }
            Kicker("Public-domain library", light = true)
            Text(
                "Atrium",
                fontFamily = Fraunces,
                fontWeight = FontWeight.Medium,
                fontStyle = FontStyle.Italic,
                fontSize = 76.sp,
                lineHeight = 68.sp,
                color = Cream,
            )
            Text(
                "One shelf. A phone and a browser. The same reader on both.",
                fontFamily = Sora,
                fontSize = 16.sp,
                lineHeight = 22.sp,
                color = Color(0xFFE7DFD2),
                modifier = Modifier.padding(top = 8.dp, bottom = 18.dp).fillMaxWidth(0.92f),
            )
            Row(
                Modifier.fillMaxWidth().drawBehind {
                    drawLine(Color.White.copy(alpha = 0.16f), Offset(0f, 0f), Offset(size.width, 0f), strokeWidth = 1f)
                }.padding(top = 16.dp),
                horizontalArrangement = Arrangement.spacedBy(22.dp),
            ) {
                Metric("200", "books")
                Metric("5", "guest")
                Metric("10", "member")
            }
        }

        Column(Modifier.padding(horizontal = 24.dp, vertical = 28.dp)) {
            Kicker(if (register) "New reader" else "Return")
            Headline(if (register) "Create an account" else "Welcome back")
            Text(
                if (register) "A member keeps a library and may take 10 books." else "Members sign in. Guests may take 5 books on this visit.",
                fontFamily = Sora,
                fontSize = 15.sp,
                lineHeight = 22.sp,
                color = Muted,
                modifier = Modifier.padding(top = 8.dp, bottom = 8.dp),
            )
            if (register) LineField("Full name", name, { name = it })
            LineField("Email", email, { email = it }, email = true)
            LineField("Password", password, { password = it }, password = true)
            if (error.isNotBlank()) {
                Text(error, color = Cinnabar, fontFamily = Sora, fontWeight = FontWeight.SemiBold, modifier = Modifier.padding(top = 12.dp))
            }
            PillButton(if (register) "Create account" else "Sign in", filled = true, modifier = Modifier.padding(top = 22.dp)) {
                onSubmit(name, email, password)
            }
            if (!register) {
                PillButton("Continue as guest", filled = false, modifier = Modifier.padding(top = 10.dp), onClick = onGuest)
            }
            Text(
                if (register) "Already reading here? Sign in" else "First visit? Create an account",
                fontFamily = Sora,
                fontSize = 14.sp,
                color = Muted,
                modifier = Modifier.padding(top = 16.dp).clickable(onClick = onSwitch),
            )
            if (!register) {
                Text(
                    "reader@atrium.library  ·  Atrium2026",
                    fontFamily = Sora,
                    fontSize = 13.sp,
                    color = Muted,
                    modifier = Modifier.padding(top = 18.dp),
                )
            }
        }
    }
}

@Composable
private fun Room(
    api: ApiClient,
    session: Session?,
    summary: CatalogSummary?,
    plan: AgentPlan?,
    tab: Int,
    onTab: (Int) -> Unit,
    onRefresh: () -> Unit,
    onLogout: () -> Unit,
    onCreateAccount: () -> Unit,
) {
    val guest = session?.kind == "guest"
    Column(Modifier.fillMaxSize().background(Paper)) {
        Column(Modifier.fillMaxWidth().padding(start = 20.dp, end = 20.dp, top = 18.dp, bottom = 8.dp)) {
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                Text("Atrium", fontFamily = Fraunces, fontStyle = FontStyle.Italic, fontSize = 32.sp, color = Ink)
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(
                        if (guest) "GUEST" else if (session?.role == "admin") "LIBRARIAN" else "MEMBER",
                        fontFamily = Sora,
                        fontWeight = FontWeight.SemiBold,
                        fontSize = 11.sp,
                        letterSpacing = 1.2.sp,
                        color = Cinnabar,
                        modifier = Modifier.padding(end = 8.dp),
                    )
                    Text(session?.name ?: "…", fontFamily = Fraunces, fontSize = 18.sp, color = Ink)
                }
            }
            Row(Modifier.fillMaxWidth().padding(top = 14.dp), horizontalArrangement = Arrangement.SpaceBetween) {
                tabs.forEachIndexed { index, label ->
                    Text(
                        label,
                        fontFamily = Sora,
                        fontWeight = if (tab == index) FontWeight.SemiBold else FontWeight.Medium,
                        fontSize = 12.sp,
                        color = if (tab == index) Ink else Muted,
                        modifier = Modifier.drawBehind {
                            if (tab == index) {
                                drawLine(Cinnabar, Offset(0f, size.height + 8f), Offset(size.width, size.height + 8f), strokeWidth = 4f)
                            }
                        }.clickable { onTab(index) }.padding(bottom = 8.dp),
                    )
                }
            }
        }
        Box(Modifier.fillMaxWidth().height(1.dp).background(Line))
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(20.dp)) {
            when (tab) {
                0 -> HomePage(session, summary, onTab)
                1 -> CatalogPage(api, guest, onRefresh)
                2 -> LibraryPage(api, guest, onCreateAccount)
                3 -> AssistantPage(api, plan, guest)
                4 -> AccountPage(session, onLogout)
                else -> AboutPage()
            }
        }
    }
}

@Composable
private fun HomePage(session: Session?, summary: CatalogSummary?, onTab: (Int) -> Unit) {
    val guest = session?.kind == "guest"
    Kicker(if (guest) "Guest mode" else "Member")
    Headline(if (guest) "Five books, then this visit ends." else "${greeting()}, ${session?.name ?: "reader"}.")
    if (guest) {
        Body("No account, no saved shelf. Downloads on a guest visit stop at five.")
    }
    Figure("${summary?.bookCount ?: 0}", "of ${summary?.target ?: 200} books")
    Figure("${session?.downloadsRemaining ?: 0}", if (guest) "left this visit" else "left on this account")
    Figure("Open", "the shelf is ready", word = true)
    Door("01", "Catalog", "Search the shared shelf.") { onTab(1) }
    Door("02", "Library", if (guest) "Guests do not keep books." else "Saved books and favorites.") { onTab(2) }
    Door("03", "Assistant", "It asks before it saves.") { onTab(3) }
}

@Composable
private fun CatalogPage(api: ApiClient, guest: Boolean, onRefresh: () -> Unit) {
    val scope = rememberCoroutineScope()
    val context = LocalView.current.context
    var query by remember { mutableStateOf("") }
    var category by remember { mutableStateOf("") }
    var categories by remember { mutableStateOf<List<String>>(emptyList()) }
    var books by remember { mutableStateOf<List<Book>>(emptyList()) }
    var selected by remember { mutableStateOf<Book?>(null) }
    var notice by remember { mutableStateOf("") }

    fun load(nextQuery: String = query, nextCategory: String = category) {
        scope.launch {
            try {
                val found = withContext(Dispatchers.IO) { api.search(nextQuery, nextCategory) }
                books = found.first
                if (found.second.isNotEmpty()) categories = found.second
                selected = null
            } catch (failure: ApiException) {
                notice = failure.message ?: "Something went wrong."
            }
        }
    }

    fun run(block: suspend () -> Unit) {
        scope.launch {
            try {
                block()
            } catch (failure: ApiException) {
                notice = failure.message ?: "Something went wrong."
            }
        }
    }

    LaunchedEffect(Unit) { load() }

    Kicker("Catalog")
    Headline("The shared shelf.")
    LineField("Title or author", query, { query = it })
    Row(
        Modifier.fillMaxWidth().padding(top = 14.dp).horizontalScroll(rememberScrollState()),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Chip("All", category.isEmpty()) {
            category = ""
            load(query, "")
        }
        categories.forEach { name ->
            Chip(name, category == name) {
                category = name
                load(query, name)
            }
        }
    }
    PillButton("Search", filled = true, modifier = Modifier.padding(top = 12.dp)) { load() }
    if (notice.isNotBlank()) Body(notice)
    Body(if (books.size == 1) "1 book" else "${books.size} books")
    books.forEach { book ->
        BookRow(book) {
            run {
                selected = withContext(Dispatchers.IO) { api.book(book.id) }
            }
        }
    }
    selected?.let { book ->
        Headline(book.title)
        Body("${book.author}. ${book.description}")
        PillButton("Download", filled = true, modifier = Modifier.padding(top = 8.dp)) {
            run {
                val bytes = withContext(Dispatchers.IO) { api.download(book.id) }
                val safe = book.title.filter { it.isLetterOrDigit() }.ifBlank { "book" }
                File(context.cacheDir, "$safe.txt").writeBytes(bytes)
                onRefresh()
                notice = "Downloaded. The number left has been updated."
            }
        }
        if (!guest) {
            PillButton("Save", filled = false, modifier = Modifier.padding(top = 8.dp)) {
                run {
                    withContext(Dispatchers.IO) { api.saveLibrary(book.id) }
                    notice = "Saved to your library."
                }
            }
            PillButton("Favorite", filled = false, modifier = Modifier.padding(top = 8.dp)) {
                run {
                    withContext(Dispatchers.IO) { api.saveFavorite(book.id) }
                    notice = "Saved to favorites."
                }
            }
        }
    }
}

@Composable
private fun LibraryPage(api: ApiClient, guest: Boolean, onCreateAccount: () -> Unit) {
    var saved by remember { mutableStateOf<List<Book>>(emptyList()) }
    var favorites by remember { mutableStateOf<List<Book>>(emptyList()) }
    LaunchedEffect(guest) {
        if (guest) return@LaunchedEffect
        try {
            val loaded = withContext(Dispatchers.IO) { api.library() to api.favorites() }
            saved = loaded.first
            favorites = loaded.second
        } catch (_: ApiException) {
        }
    }
    Kicker("My Library")
    if (guest) {
        Headline("This visit keeps nothing.")
        Body("Create an account to keep favorites, and to let the assistant save a book after you confirm.")
        Text(
            "Create an account",
            fontFamily = Sora,
            fontWeight = FontWeight.SemiBold,
            fontSize = 15.sp,
            color = Ink,
            modifier = Modifier.padding(top = 18.dp).clickable(onClick = onCreateAccount),
        )
    } else {
        Headline(if (saved.isEmpty()) "Nothing saved yet." else "Saved with this account.")
        Body("Library")
        if (saved.isEmpty()) Body("None yet.") else saved.forEach { BookRow(it) {} }
        Body("Favorites")
        if (favorites.isEmpty()) Body("None yet.") else favorites.forEach { BookRow(it) {} }
    }
}

@Composable
private fun AssistantPage(api: ApiClient, plan: AgentPlan?, guest: Boolean) {
    val scope = rememberCoroutineScope()
    var message by remember { mutableStateOf("") }
    var turns by remember { mutableStateOf(listOf<Pair<Boolean, String>>()) }
    var books by remember { mutableStateOf<List<Book>>(emptyList()) }
    var pending by remember { mutableStateOf<Book?>(null) }
    var notice by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }

    Kicker("Assistant")
    Headline("The librarian stays in the room.")
    Body(plan?.rule ?: "The assistant searches this shelf, then asks before it saves.")
    turns.forEach { (mine, text) ->
        Text(
            text,
            fontFamily = Sora,
            fontWeight = if (mine) FontWeight.SemiBold else FontWeight.Normal,
            fontSize = 15.sp,
            lineHeight = 22.sp,
            color = if (mine) Ink else Muted,
            modifier = Modifier.padding(top = 10.dp),
        )
    }
    LineField("Ask about a book", message, { message = it })
    PillButton(if (busy) "Checking the shelf" else "Ask", filled = true, modifier = Modifier.padding(top = 12.dp)) {
        val text = message.trim()
        if (text.isEmpty() || busy) return@PillButton
        scope.launch {
            busy = true
            notice = ""
            try {
                val history = JSONArray()
                turns.forEach { (mine, line) ->
                    history.put(JSONObject().put("role", if (mine) "user" else "assistant").put("text", line))
                }
                val reply = withContext(Dispatchers.IO) { api.agentAsk(text, history) }
                val answer = reply.optString("reply")
                turns = turns + (true to text) + (false to answer)
                val found = reply.optJSONArray("books")
                books = if (found == null) emptyList() else List(found.length()) { index ->
                    val book = found.getJSONObject(index)
                    Book(
                        id = book.getInt("id"),
                        title = book.getString("title"),
                        author = book.optString("author"),
                        category = book.optString("category"),
                        description = book.optString("description"),
                    )
                }
                val save = reply.optJSONObject("pending_save")
                pending = if (save == null || save.length() == 0) null else Book(
                    id = save.getInt("id"),
                    title = save.getString("title"),
                    author = save.optString("author"),
                    category = save.optString("category"),
                    description = save.optString("description"),
                )
                message = ""
            } catch (failure: ApiException) {
                notice = failure.message ?: "The assistant could not answer."
            } finally {
                busy = false
            }
        }
    }
    if (notice.isNotBlank()) Body(notice)
    books.forEach { book -> BookRow(book) {} }
    if (!guest && pending != null) {
        Body("Save ${pending?.title} to your library?")
        PillButton("Not now", filled = false, modifier = Modifier.padding(top = 8.dp)) { pending = null }
        PillButton("Yes, save it", filled = true, modifier = Modifier.padding(top = 8.dp)) {
            val book = pending ?: return@PillButton
            scope.launch {
                try {
                    withContext(Dispatchers.IO) { api.agentSave(book.id) }
                    notice = "Saved to your library."
                    pending = null
                } catch (failure: ApiException) {
                    notice = failure.message ?: "Could not save that book."
                }
            }
        }
    }
}

@Composable
private fun AboutPage() {
    Kicker("About")
    Headline("Why Atrium")
    Body("An atrium is the open hall in the middle of a building, the room the other rooms open into. The name comes from that. Atrium is one library with two doors, the phone and the website, and both doors open into the same accounts and the same shelf.")
    Body("Its purpose is a public reading room. A guest may take 5 books in one visit. A member may take 10 on the account. The assistant stands inside the hall and uses this shelf, and it asks before it saves a book.")
}

@Composable
private fun Chip(label: String, selected: Boolean, onClick: () -> Unit) {
    Text(
        label,
        fontFamily = Sora,
        fontWeight = if (selected) FontWeight.SemiBold else FontWeight.Medium,
        fontSize = 13.sp,
        color = if (selected) Cream else Ink,
        modifier = Modifier
            .padding(end = 8.dp)
            .background(if (selected) Cinnabar else Color.Transparent, RoundedCornerShape(999.dp))
            .border(1.dp, if (selected) Cinnabar else Line, RoundedCornerShape(999.dp))
            .clickable(onClick = onClick)
            .padding(horizontal = 14.dp, vertical = 8.dp),
    )
}

@Composable
private fun BookRow(book: Book, onClick: () -> Unit) {
    Column(
        Modifier.fillMaxWidth().padding(top = 8.dp).drawBehind {
            drawLine(Line, Offset(0f, 0f), Offset(size.width, 0f), strokeWidth = 2f)
        }.clickable(onClick = onClick).padding(top = 10.dp, bottom = 4.dp),
    ) {
        Text(book.title, fontFamily = Fraunces, fontSize = 22.sp, color = Ink)
        Text("${book.author} · ${book.category}", fontFamily = Sora, fontSize = 13.sp, color = Muted)
    }
}

@Composable
private fun AccountPage(session: Session?, onLogout: () -> Unit) {
    val guest = session?.kind == "guest"
    val access = when {
        guest -> "Guest mode"
        session?.role == "admin" -> "Librarian"
        else -> "Member"
    }
    Kicker("Account")
    Headline(session?.name ?: "Account")
    IdentityRow("Access", access)
    IdentityRow("Email", session?.email ?: "None for a guest")
    IdentityRow("Downloads", "${session?.downloadLimit ?: 0} per ${session?.limitScope ?: "session"}")
    PillButton("Log out", filled = true, modifier = Modifier.padding(top = 22.dp), onClick = onLogout)
}

@Composable
private fun Kicker(text: String, light: Boolean = false) {
    Text(
        text.uppercase(),
        fontFamily = Sora,
        fontWeight = FontWeight.SemiBold,
        fontSize = 11.sp,
        letterSpacing = 1.8.sp,
        color = if (light) Color(0xFFE7B5A4) else Cinnabar,
    )
}

@Composable
private fun Headline(text: String) {
    Text(
        text,
        fontFamily = Fraunces,
        fontWeight = FontWeight.Medium,
        fontStyle = FontStyle.Italic,
        fontSize = 38.sp,
        lineHeight = 40.sp,
        color = Ink,
        modifier = Modifier.padding(top = 8.dp),
    )
}

@Composable
private fun Body(text: String) {
    Text(text, fontFamily = Sora, fontSize = 15.sp, lineHeight = 22.sp, color = Muted, modifier = Modifier.padding(top = 10.dp, bottom = 6.dp))
}

@Composable
private fun Metric(value: String, label: String) {
    Column {
        Text(value, fontFamily = Fraunces, fontStyle = FontStyle.Italic, fontSize = 34.sp, color = Cream)
        Text(label, fontFamily = Sora, fontSize = 12.sp, color = Color(0xFFCBBFAE))
    }
}

@Composable
private fun Figure(value: String, caption: String, word: Boolean = false) {
    Column(
        Modifier.fillMaxWidth().padding(top = 8.dp).drawBehind {
            drawLine(Line, Offset(0f, 0f), Offset(size.width, 0f), strokeWidth = 2f)
        }.padding(top = 14.dp, bottom = 8.dp),
    ) {
        Text(
            value,
            fontFamily = Fraunces,
            fontStyle = FontStyle.Italic,
            fontWeight = FontWeight.Medium,
            fontSize = if (word) 42.sp else 56.sp,
            color = Ink,
        )
        Text(caption, fontFamily = Sora, fontSize = 14.sp, color = Muted)
    }
}

@Composable
private fun Door(index: String, title: String, body: String, onClick: () -> Unit) {
    Column(
        Modifier.fillMaxWidth().padding(top = 12.dp).border(1.dp, Line).background(Cream).clickable(onClick = onClick).padding(16.dp),
    ) {
        Text(index, fontFamily = Fraunces, fontStyle = FontStyle.Italic, fontSize = 14.sp, color = Cinnabar)
        Text(title, fontFamily = Fraunces, fontSize = 26.sp, color = Ink, modifier = Modifier.padding(top = 2.dp))
        Text(body, fontFamily = Sora, fontSize = 14.sp, color = Muted, modifier = Modifier.padding(top = 4.dp))
    }
}

@Composable
private fun IdentityRow(label: String, value: String) {
    Column(
        Modifier.fillMaxWidth().padding(top = 8.dp).drawBehind {
            drawLine(Line, Offset(0f, 0f), Offset(size.width, 0f), strokeWidth = 2f)
        }.padding(top = 12.dp, bottom = 4.dp),
    ) {
        Text(label.uppercase(), fontFamily = Sora, fontWeight = FontWeight.SemiBold, fontSize = 11.sp, letterSpacing = 1.2.sp, color = Muted)
        Text(value, fontFamily = Fraunces, fontSize = 22.sp, color = Ink, modifier = Modifier.padding(top = 4.dp))
    }
}

@Composable
private fun LineField(
    label: String,
    value: String,
    onValue: (String) -> Unit,
    email: Boolean = false,
    password: Boolean = false,
) {
    Column(Modifier.fillMaxWidth().padding(top = 16.dp)) {
        Text(label.uppercase(), fontFamily = Sora, fontWeight = FontWeight.SemiBold, fontSize = 11.sp, letterSpacing = 1.2.sp, color = Muted)
        BasicTextField(
            value = value,
            onValueChange = onValue,
            singleLine = true,
            textStyle = TextStyle(fontFamily = Sora, fontSize = 16.sp, color = Ink),
            cursorBrush = SolidColor(Cinnabar),
            visualTransformation = if (password) PasswordVisualTransformation() else VisualTransformation.None,
            keyboardOptions = KeyboardOptions(
                keyboardType = when {
                    email -> KeyboardType.Email
                    password -> KeyboardType.Password
                    else -> KeyboardType.Text
                },
            ),
            modifier = Modifier.fillMaxWidth().padding(top = 8.dp).drawBehind {
                drawLine(LineStrong, Offset(0f, size.height), Offset(size.width, size.height), strokeWidth = 2.5f)
            }.padding(bottom = 8.dp),
        )
    }
}

@Composable
private fun PillButton(label: String, filled: Boolean, modifier: Modifier = Modifier, onClick: () -> Unit) {
    Text(
        label,
        fontFamily = Sora,
        fontWeight = FontWeight.SemiBold,
        fontSize = 15.sp,
        color = if (filled) Cream else Ink,
        textAlign = TextAlign.Center,
        modifier = modifier.fillMaxWidth().background(if (filled) Cinnabar else Color.Transparent, androidx.compose.foundation.shape.RoundedCornerShape(999.dp))
            .border(if (filled) 0.dp else 1.dp, if (filled) Cinnabar else LineStrong, androidx.compose.foundation.shape.RoundedCornerShape(999.dp))
            .clickable(onClick = onClick)
            .padding(vertical = 14.dp),
    )
}

private fun greeting(): String {
    val hour = java.util.Calendar.getInstance().get(java.util.Calendar.HOUR_OF_DAY)
    return when {
        hour < 12 -> "Good morning"
        hour < 18 -> "Good afternoon"
        else -> "Good evening"
    }
}
