const API = "http://127.0.0.1:8000";

let expenseChart = null; // Fix chart refresh

// LOAD WALLETS
async function loadWallets() {
    const data = await fetch(API + "/wallets").then(r => r.json());

    let html = "";
    data.forEach(w => {
        html += `<option value="${w[0]}">${w[1]} (₹${w[2]})</option>`;
    });

    document.getElementById("wallet").innerHTML = html;
}


// LOAD SUMMARY
async function loadSummary() {

try {
    const start = document.getElementById("startDate").value;
    const end = document.getElementById("endDate").value;

    let query = "";

    if(start && end){
        query = `?start=${start}&end=${end}`;
    }

    const b = await fetch(API + "/summary/balance" + query).then(r => r.json());
    const i = await fetch(API + "/summary/income" + query).then(r => r.json());
    const e = await fetch(API + "/summary/expense" + query).then(r => r.json());
    const a = await fetch(API + "/summary/assets" + query).then(r => r.json());
    const s = await fetch(API + "/summary/savings" + query).then(r => r.json());

    document.getElementById("balance").innerText = "₹" + (b.balance || 0);
    document.getElementById("income").innerText = "₹" + (i.income || 0);
    document.getElementById("expense").innerText = "₹" + (e.expense || 0);
    document.getElementById("assets").innerText = "₹" + (a.assets || 0);
    document.getElementById("savings").innerText = "₹" + (s.savings || 0);


    // CATEGORY
    const cat = await fetch(API + "/summary/category" + query).then(r => r.json());
    document.getElementById("categoryData").innerText =
        cat.map(c => `${c.category}: ₹${c.total}`).join("\n") || "No data";


    // INCOME SOURCE
    const src = await fetch(API + "/summary/income-by-source" + query).then(r => r.json());
    document.getElementById("incomeSource").innerText =
        src.map(x => `${x.source}: ₹${x.total}`).join("\n") || "No data";


    // INCOME WALLET
    const w = await fetch(API + "/summary/income-by-wallet" + query).then(r => r.json());
    document.getElementById("incomeWallet").innerText =
        w.map(x => `${x.wallet}: ₹${x.total}`).join("\n") || "No data";


    // ASSETS CATEGORY
    const assets = await fetch(API + "/assets").then(r => r.json());
    document.getElementById("assetData").innerText =
        assets.map(a => `${a.name}: ₹${a.value}`).join("\n") || "No assets";


    loadExpenseChart(start,end);

} catch(err){
    console.log("Error:", err);
}

}


// ADD ASSET
async function addAsset() {

    let nameValue = document.getElementById("asset_type").value;
    let amountValue = document.getElementById("asset_value").value;

    if (!nameValue || !amountValue) {
        alert("Enter asset details");
        return;
    }

    await fetch(`${API}/asset?name=${encodeURIComponent(nameValue)}&value=${amountValue}`, {
        method: "POST"
    });

    document.getElementById("asset_type").value = "";
    document.getElementById("asset_value").value = "";

    loadSummary();
}


// ADD EXPENSE
async function addExpense() {

    const wallet = document.getElementById("wallet").value;
    const category = document.getElementById("category").value;
    const amount = document.getElementById("expense_amount").value;

    const today = new Date().toISOString().split('T')[0];

    if (!amount || amount <= 0) {
        alert("Enter valid expense");
        return;
    }

    await fetch(`${API}/expense?wallet_id=${wallet}&category=${category}&amount=${amount}&date=${today}`, {
        method: "POST"
    });

    document.getElementById("expense_amount").value = "";

    loadSummary();
}
// ADD INCOME
async function addIncome() {

    const wallet = document.getElementById("wallet").value;
    const source = document.getElementById("source").value;
    const amount = document.getElementById("income_amount").value;

    const today = new Date().toISOString().split('T')[0];

    if (!amount || amount <= 0) {
        alert("Enter valid income");
        return;
    }

    await fetch(`${API}/income?wallet_id=${wallet}&source=${source}&amount=${amount}&date=${today}`, {
        method: "POST"
    });

    document.getElementById("income_amount").value = "";

    loadSummary();
}

// AI
async function askAI() {

    const q = document.getElementById("aiQuestion").value;

    const res = await fetch(`${API}/ai/ask?question=${q}`);
    const data = await res.json();

    document.getElementById("aiAnswer").innerText = data.answer;
}


// LOAD CHART
async function loadExpenseChart(start,end){

try{

    let query = "";

    if(start && end){
        query = `?start=${start}&end=${end}`;
    }

    const data = await fetch(API + "/summary/category" + query)
    .then(r=>r.json());

    const labels = data.map(x => x.category);
    const values = data.map(x => x.total);

    const ctx = document.getElementById('expenseChart');

    // Destroy old chart
    if(expenseChart){
        expenseChart.destroy();
    }

    expenseChart = new Chart(ctx, {
        type: 'pie',
        data: {
            labels: labels,
            datasets: [{
                data: values
            }]
        },
        options:{
            responsive:true,
            maintainAspectRatio:false
        }
    });

}catch(err){
console.log("Chart Error:", err);
}

}
let page = 1;
const limit = 10;


// LOAD TRANSACTIONS
async function loadTransactions(){

const data = await fetch(`${API}/transactions?page=${page}&limit=${limit}`)
.then(r=>r.json());

let html = "";

data.forEach(t=>{
html += `
<tr>
<td>${t.date}</td>
<td>${t.type}</td>
<td>${t.category}</td>
<td>${t.wallet}</td>
<td>₹${t.amount}</td>

<td>
<button onclick="editTransaction(${t.id})">✏️</button>
<button onclick="deleteTransaction(${t.id})" class="danger">🗑</button>
</td>

</tr>
`;
});

document.getElementById("history").innerHTML = html;
document.getElementById("pageInfo").innerText = `Page ${page}`;

}
async function deleteTransaction(id){

if(confirm("Delete this transaction?")){

await fetch(API + "/transaction/delete?id=" + id,{
method:"DELETE"
});

loadTransactions();
loadSummary();

}

}
async function editTransaction(id){

let amount = prompt("Enter new amount");

if(!amount) return;

await fetch(API + `/transaction/edit?id=${id}&amount=${amount}`,{
method:"PUT"
});

loadTransactions();
loadSummary();

}
// NEXT PAGE
function nextPage(){
page++;
loadTransactions();
}


// PREVIOUS PAGE
function prevPage(){
if(page>1){
page--;
loadTransactions();
}
}
// INIT
window.onload = () => {
    loadWallets();
    loadSummary();
    loadTransactions();
};