// Global variables
let playerStats = {
    availabilityRate: 0,
    gamesPlayed: 0,
    upcomingGames: 0
};

let monthlyStatsChart = null;

// Initialize the dugout page
document.addEventListener('DOMContentLoaded', function() {
    loadFixtures();
    loadPlayerStats();
});

// Load fixtures from the server
function loadFixtures() {
    fetch('/fixtures/')
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success') {
                updateFixturesDisplay(data.fixtures);
                updateQuickStats(data.stats);
            }
        })
        .catch(error => console.error('Error loading fixtures:', error));
}

// Update the fixtures display
function updateFixturesDisplay(fixtures) {
    const fixturesContainer = document.getElementById('upcomingFixtures');
    fixturesContainer.innerHTML = ''; // Clear existing content
    
    if (fixtures.length === 0) {
        fixturesContainer.innerHTML = `
            <div class="no-fixtures">
                <p>No upcoming fixtures scheduled</p>
            </div>
        `;
        return;
    }
    
    // Sort fixtures by date
    fixtures.sort((a, b) => new Date(a.date) - new Date(b.date));
    
    fixtures.forEach(fixture => {
        const fixtureCard = createFixtureCard(fixture);
        fixturesContainer.appendChild(fixtureCard);
    });
}

// Create a fixture card element
function createFixtureCard(fixture) {
    // Implementation will be added
}

// Load and display player statistics
function loadPlayerStats() {
    fetch('/player-stats/')
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success') {
                updateStatistics(data.stats);
                initializeMonthlyStatsChart(data.monthlyStats);
            }
        })
        .catch(error => console.error('Error loading player stats:', error));
}

// Update quick statistics
function updateQuickStats(stats) {
    document.getElementById('availabilityRate').textContent = `${stats.availabilityRate}%`;
    document.getElementById('gamesPlayed').textContent = stats.gamesPlayed;
    document.getElementById('upcomingGames').textContent = stats.upcomingGames;
}

// Initialize the monthly statistics chart
function initializeMonthlyStatsChart(monthlyData) {
    const ctx = document.getElementById('monthlyStats').getContext('2d');
    
    if (monthlyStatsChart) {
        monthlyStatsChart.destroy();
    }
    
    monthlyStatsChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: monthlyData.labels,
            datasets: [{
                label: 'Availability Rate',
                data: monthlyData.values,
                borderColor: '#2B4C3F',
                backgroundColor: 'rgba(43, 76, 63, 0.1)',
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    max: 100,
                    ticks: {
                        callback: value => `${value}%`
                    }
                }
            }
        }
    });
}

// Toggle availability for a fixture
function toggleAvailability(fixtureId, isAvailable) {
    fetch(`/toggle-availability/${fixtureId}/`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value
        },
        body: JSON.stringify({ is_available: isAvailable })
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === 'success') {
            // Update the UI
            loadFixtures();
            loadPlayerStats();
        }
    })
    .catch(error => console.error('Error toggling availability:', error));
}

// View squad for a fixture
function viewSquad(fixtureId) {
    // Implementation will be added
} 